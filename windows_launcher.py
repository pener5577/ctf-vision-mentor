"""Windows GUI entry point: one window owns one loopback server."""
import argparse
from contextlib import contextmanager
import errno
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import socket
import sys
import threading

import mentor


TITLE = "CTF 视觉导师 · 启动器"
DEFAULT_PORT = 8765


class DesktopServer(mentor.ThreadingHTTPServer):
    # On Windows, SO_REUSEADDR can allow a second listener on the same port.
    allow_reuse_address = False
    allow_reuse_port = False

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        return super().server_bind()


def bind_desktop(address, handler):
    try:
        return DesktopServer(address, handler)
    except OSError as exc:
        # Windows can report 10013 for an exclusively owned or reserved port.
        if not address[1] or (exc.errno != errno.EADDRINUSE
                               and getattr(exc, "winerror", None) not in (10013, 10048)):
            raise
    # Never attach to, probe or stop the process that owns the requested port.
    return DesktopServer((address[0], 0), handler)


@contextmanager
def running_service(port=DEFAULT_PORT):
    with mentor.create_server(port, server_factory=bind_desktop, require_assets=True) as server:
        worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1},
                                  name="mentor-loopback", daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def check_workbench(port):
    """Exercise the frozen resources, a real local route and fixture; no browser or provider."""
    def read(path, payload=None):
        http = HTTPConnection(mentor.HOST, port, timeout=5)
        try:
            if payload is None:
                http.request("GET", path)
            else:
                http.request("POST", path, body=json.dumps(payload).encode("utf-8"),
                             headers={"Content-Type": "application/json"})
            response = http.getresponse()
            if response.status != 200:
                raise ValueError("本地工作台自检未通过。")
            return response.read()
        finally:
            http.close()

    if b'id="plan-build"' not in read("/") or not read("/plan.js"):
        raise ValueError("工作台页面不完整。")
    sample = read("/practice/files/mentor.png")
    if sample[:8] != b"\x89PNG\r\n\x1a\n" or sample[16:24] != bytes.fromhex("0000002000000010"):
        raise ValueError("本地样本不完整。")
    plan = json.loads(read("/api/plan", {"mode": "challenge", "text": "读取 PNG 宽度"}))
    if not any(step.get("demo") == "png_dimensions" for step in plan["steps"]):
        raise ValueError("本地步骤转换自检未通过。")


def example_folder():
    """Resolve only the shipped example directory; never use cwd or a user-provided path."""
    frozen = getattr(sys, "frozen", False)
    anchor = Path(sys.executable if frozen else __file__).resolve(strict=True).parent
    folder = anchor / "examples" if frozen else anchor / "examples" / "guided-plans"
    names = ("challenge.txt", "reference.md", "mentor.png") if frozen else ("challenge.txt", "reference.md")
    # Reject an incomplete installation or a substituted symlink/junction. There is no fallback.
    if folder.resolve(strict=True) != folder or not folder.is_dir():
        raise OSError("示例文件夹不可用。")
    for name in names:
        item = folder / name
        if item.resolve(strict=True) != item or not item.is_file():
            raise OSError("示例文件不完整。")
    return folder


def open_examples():
    try:
        os.startfile(str(example_folder()), "open")  # Open a known folder, never a sample or command.
    except (OSError, RuntimeError):
        return "未能打开随附示例。请检查示例文件是否齐全，或重新解压程序。"
    return ("示例已打开：任选 challenge.txt 或 reference.md，PNG 演示使用同目录的 mentor.png。"
            if getattr(sys, "frozen", False) else
            "题面和 WP 示例已打开。源码版的 PNG 样本位于项目的 web/practice/files/mentor.png。")


def launcher_view(root, server, port):
    from tkinter import StringVar, ttk

    url = f"http://{mentor.HOST}:{server.server_port}/"
    root.title(TITLE)
    root.resizable(True, False)
    panel = ttk.Frame(root, padding=(24, 18))
    panel.pack(fill="both", expand=True)
    ttk.Label(panel, text="CTF 视觉导师", font=("Microsoft YaHei UI", 17, "bold")).pack(anchor="w")
    ttk.Label(panel, text="本机工作台已启动。请在浏览器内学习，并保留此启动器窗口。").pack(anchor="w", pady=(8, 2))
    if port and server.server_port != port:
        ttk.Label(panel, text=f"端口 {port} 不可用，已改用下面的本机地址。").pack(anchor="w")
    address = ttk.Entry(panel, width=46, state="readonly")
    # Keep the variable alive; Tcl does not own the Python wrapper.
    address.variable = StringVar(root, url)
    address.configure(textvariable=address.variable)
    address.pack(fill="x", pady=(6, 8))
    ttk.Label(panel, text="初次使用？打开示例文件夹，再到网页选择题面或 WP。").pack(anchor="w", pady=(0, 4))
    status = StringVar(root, "退出会停止服务。请先在网页中导出需要保留的记录。")
    ttk.Label(panel, textvariable=status, wraplength=420).pack(anchor="w")
    actions = ttk.Frame(panel)
    actions.pack(fill="x", pady=(14, 0))

    def open_browser():
        try:
            os.startfile(url)  # Windows URL association; no shell commands or external addresses.
        except OSError:
            status.set("未能打开默认浏览器；请复制上面的地址，在浏览器中打开。")

    ttk.Button(actions, text="打开工作台", command=open_browser).pack(side="left")
    ttk.Button(actions, text="打开示例文件夹", command=lambda: status.set(open_examples())).pack(side="left", padx=(6, 12))
    ttk.Button(actions, text="停止服务并退出", command=root.quit).pack(side="right")
    root.protocol("WM_DELETE_WINDOW", root.quit)
    return open_browser


def main(argv=None):
    # Windowed PyInstaller has no console; stdlib diagnostics should not crash
    # while handling e.g. a disconnected HTTP client.
    for stream in ("stdout", "stderr"):
        if getattr(sys, stream) is None:
            setattr(sys, stream, open(os.devnull, "w", encoding="utf-8"))
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="本机首选端口（0 表示系统分配）")
    parser.add_argument("--no-browser", action="store_true", help="启动后不自动打开浏览器")
    parser.add_argument("--self-test", action="store_true", help="运行离线自检并退出")
    args = parser.parse_args(argv)
    root = None
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        if not 0 <= args.port <= 65535:
            raise ValueError("端口必须在 0 到 65535 之间。")
        with running_service(0 if args.self_test else args.port) as server:
            open_browser = launcher_view(root, server, args.port)
            if args.self_test:
                root.update_idletasks()  # Exercises Tk/ttk resources in the distribution.
                example_folder()  # Verify distribution layout without displaying a file manager.
                check_workbench(server.server_port)
            else:
                root.deiconify()
                if not args.no_browser:
                    root.after_idle(open_browser)
                root.mainloop()
        return 0
    except Exception as exc:
        # Do not show environment values or user data in a failure dialog.
        message = ("工作台未能启动。请确认已完整解压或重新安装，"
                   "并检查模型环境变量与本机监听权限。")
        if args.self_test:
            print(f"{message} ({type(exc).__name__})", file=sys.stderr)
        elif root is not None:
            from tkinter import messagebox
            messagebox.showerror(TITLE, message, parent=root)
        elif os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, TITLE, 0x10)
        return 1
    finally:
        if root is not None:
            root.destroy()


if __name__ == "__main__":
    raise SystemExit(main())
