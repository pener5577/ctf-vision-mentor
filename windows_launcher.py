"""Windows GUI entry point: one window owns one loopback server."""
import argparse
from contextlib import contextmanager
import errno
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from queue import Empty, Queue
import socket
import subprocess
import sys
import threading

import mentor


TITLE = "CTF 视觉导师 · 启动器"
DESKTOP_TITLE = "CTF 视觉导师 · 桌面工作台"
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
    from path_settings_gui import PathSettingsDialog, open_practice_folder
    from tools.mentor_tk_theme import apply_theme

    url = f"http://{mentor.HOST}:{server.server_port}/"
    root.title(TITLE)
    apply_theme(root)
    root.resizable(True, False)
    panel = ttk.Frame(root, padding=(24, 18))
    panel.pack(fill="both", expand=True, padx=10, pady=10)
    ttk.Label(panel, text="CTF 视觉导师", style="Brand.TLabel", font=("Microsoft YaHei UI", 17, "bold")).pack(anchor="w")
    ttk.Label(panel, text="本机工作台已启动。请在浏览器内学习，并保留此启动器窗口。").pack(anchor="w", pady=(8, 2))
    if port and server.server_port != port:
        ttk.Label(panel, text=f"端口 {port} 不可用，已改用下面的本机地址。", style="Notice.TLabel").pack(anchor="w")
    address = ttk.Entry(panel, width=46, state="readonly")
    # Keep the variable alive; Tcl does not own the Python wrapper.
    address.variable = StringVar(root, url)
    address.configure(textvariable=address.variable)
    address.pack(fill="x", pady=(6, 8))
    ttk.Label(panel, text="初次使用？打开示例文件夹，再到网页选择题面或 WP。", style="Hint.TLabel").pack(anchor="w", pady=(0, 4))
    status = StringVar(root, "退出会停止服务。请先在网页中导出需要保留的记录。")
    ttk.Label(panel, textvariable=status, style="Hint.TLabel", wraplength=420).pack(anchor="w")
    actions = ttk.Frame(panel)
    actions.pack(fill="x", pady=(14, 0))

    def open_browser():
        try:
            os.startfile(url)  # Windows URL association; no shell commands or external addresses.
        except OSError:
            status.set("未能打开默认浏览器；请复制上面的地址，在浏览器中打开。")

    ttk.Button(actions, text="打开工作台", style="Primary.TButton", command=open_browser).pack(side="left")
    ttk.Button(actions, text="打开示例文件夹", command=lambda: status.set(open_examples())).pack(side="left", padx=(6, 12))
    ttk.Button(actions, text="停止服务并退出", command=root.quit).pack(side="right")
    personal = ttk.Frame(panel)
    personal.pack(fill="x", pady=(8, 0))
    ttk.Button(personal, text="我的路径设置", command=lambda: PathSettingsDialog(root, status.set)).pack(side="left")
    ttk.Button(personal, text="打开个人练习目录", command=lambda: status.set(open_practice_folder())).pack(side="left", padx=6)
    root.protocol("WM_DELETE_WINDOW", root.quit)
    return open_browser


def desktop_host():
    # Never resolve a GUI executable from PATH or the user's current directory.
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent / "_internal" / "desktop"
    else:
        base = Path(__file__).resolve().parent / "build" / "desktop-host"
    host = base / "MentorWindow.exe"
    if not host.is_file():
        raise FileNotFoundError("桌面窗口组件缺失。源码版请先构建 desktop_host_build.py。")
    return host


def desktop_view(root, server, self_test=False):
    from path_settings_gui import PathSettingsDialog, open_practice_folder
    from tkinter import messagebox

    args = [str(desktop_host()), f"http://{mentor.HOST}:{server.server_port}/"]
    # Only the Python backend needs model service credentials; don't pass them to the renderer.
    keep = ("SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "APPDATA", "LOCALAPPDATA",
            "USERPROFILE", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432", "SYSTEMDRIVE",
            "USERNAME", "USERDOMAIN", "HOMEDRIVE", "HOMEPATH", "PROCESSOR_ARCHITECTURE")
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    options = dict(cwd=Path(args[0]).parent, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                   stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    if self_test:
        result = subprocess.run([*args, "--self-test"], timeout=50, **options)
        if result.returncode or b"WEBVIEW2_OK" not in result.stdout.splitlines():
            raise RuntimeError("桌面渲染自检失败。")
        return

    # Only fixed menu events cross this pipe. The page has no Python/OS/JS bridge.
    events = Queue()
    dialog = None
    with subprocess.Popen(args, **options) as child:
        def read_menu():
            for line in child.stdout:
                item = line.strip()
                if item in (b"SETTINGS", b"EXAMPLES", b"PRACTICE"):
                    events.put(item)

        def pump():
            nonlocal dialog
            if child.poll() is not None:
                root.quit()
                return
            try:
                while True:
                    item = events.get_nowait()
                    if item == b"EXAMPLES":
                        result = open_examples()
                        if result.startswith("未能"):
                            messagebox.showerror(DESKTOP_TITLE, result, parent=root)
                    elif item == b"PRACTICE":
                        result = open_practice_folder()
                        if not result.startswith("已打开"):
                            messagebox.showinfo(DESKTOP_TITLE, result, parent=root)
                    elif dialog is None or not dialog.win.winfo_exists():
                        dialog = PathSettingsDialog(root)
                    else:
                        dialog.win.lift()
            except Empty:
                pass
            root.after(100, pump)
        threading.Thread(target=read_menu, name="mentor-window-menu", daemon=True).start()
        root.after(0, pump)
        try:
            root.mainloop()
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=10)
        if child.returncode:
            raise RuntimeError("WebView2 桌面窗口未能正常启动或已异常退出。")


def main(argv=None):
    # Windowed PyInstaller has no console; stdlib diagnostics should not crash
    # while handling e.g. a disconnected HTTP client.
    for stream in ("stdout", "stderr"):
        if getattr(sys, stream) is None:
            setattr(sys, stream, open(os.devnull, "w", encoding="utf-8"))
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="本机首选端口（0 表示系统分配）")
    parser.add_argument("--no-browser", action="store_true", help="兼容模式：只显示旧版服务控制面板")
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
            if args.self_test:
                example_folder()  # Verify distribution layout without displaying a file manager.
                check_workbench(server.server_port)
                desktop_view(root, server, self_test=True)
            elif args.no_browser:
                launcher_view(root, server, args.port)
                root.deiconify()
                root.mainloop()
            else:
                desktop_view(root, server)
        return 0
    except Exception as exc:
        # Do not show environment values or user data in a failure dialog.
        message = ("桌面工作台未能启动。请确认已完整解压或重新安装，"
                   "并已安装 Microsoft Edge WebView2 Runtime。源码运行请先构建桌面窗口组件。"
                   "如仍失败，请检查模型环境变量与本机监听权限。不会自动打开浏览器。")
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
