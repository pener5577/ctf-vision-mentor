"""Send one explicit visual-coaching request to an existing Codex chat."""
import argparse
from contextlib import contextmanager
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
import uuid


LIFETIME = 300
STATES = {
    "sending": "正在发送本帧",
    "queued": "已排队，等待本对话",
    "asleep": "已排队，请回到原对话说“处理控件请求”",
    "unknown": "送达未确认，可在原对话说“处理控件请求”",
    "claimed": "本对话正在处理这一帧",
    "done": "这一步已结束，由你操作",
    "cancelled": "已收回，由你操作",
    "expired": "本帧已过期，由你操作",
    "failed": "本帧已保存，发送失败；在原对话说“处理控件请求”",
}
PENDING = {"sending", "queued", "asleep", "unknown", "failed", "claimed"}
LOCAL_LOCK = threading.Lock()


def write_state(path, state):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


@contextmanager
def locked(directory):
    with LOCAL_LOCK, (directory / ".lock").open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            if not stream.tell():
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def current(directory):
    pointer = directory / "current.json"
    if not pointer.exists():
        return None, None
    ident = str(uuid.UUID(json.loads(pointer.read_text(encoding="utf-8"))["id"]))
    path = directory / ident / "request.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    if state["status"] in PENDING and time.time() >= state["expires"]:
        state["status"] = "expired"
        write_state(path, state)
    return path, state


def target_is_foreground(target):
    if os.name != "nt":
        return False
    from ctypes import wintypes
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user.GetForegroundWindow()
    if hwnd != target["hwnd"] or user.IsIconic(wintypes.HWND(hwnd)):
        return False
    pid = wintypes.DWORD()
    user.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    return pid.value == target["pid"]


def checked_look_frame(mode, png, target, region):
    """Return geometry only; the caller must already have removed all other pixels."""
    if mode != "look":
        raise ValueError("局部截图只适用于「你看一看」。")
    if region.check_target(target) is False:
        raise ValueError("选区对应的窗口已变化。")
    geometry = region.describe()
    sw, sh = geometry["source"]
    x, y, w, h = geometry["rect"]
    if (not all(type(n) is int for n in (sw, sh, x, y, w, h))
            or min(sw, sh, w, h) < 1 or min(x, y) < 0 or x + w > sw or y + h > sh):
        raise ValueError("选区超出窗口，请重新框选。")
    # The first PNG chunk must be IHDR; verify actual frame size before writing or queueing.
    if (len(png) < 33 or png[8:16] != b"\x00\x00\x00\rIHDR"
            or int.from_bytes(png[16:20], "big") != w or int.from_bytes(png[20:24], "big") != h):
        raise ValueError("本帧像素尺寸与确认的选区不一致，未发送。")
    return {"source": [sw, sh], "rect": [x, y, w, h]}


class ControllerRelay:
    def __init__(self, session_dir, thread, codex=None):
        self.thread = str(uuid.UUID(str(thread)))
        self.base = Path(session_dir).resolve() / self.thread
        self.base.mkdir(parents=True, exist_ok=True)
        self.codex = codex or shutil.which("codex")

    def status(self):
        with locked(self.base):
            _, state = current(self.base)
            if not state:
                return False, "由你操作"
            return state["status"] in PENDING, STATES[state["status"]]

    def cancel(self):
        with locked(self.base):
            path, state = current(self.base)
            if state and state["status"] in PENDING:
                state["status"] = "cancelled"
                write_state(path, state)
            return "由你操作"

    def submit(self, mode, png, target, *, look_region=None):
        if mode not in {"look", "act"} or not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("无有效窗口截图")
        geometry = checked_look_frame(mode, png, target, look_region) if look_region is not None else None
        if not self.codex:
            raise ValueError("未找到支持 queue 的 Codex CLI")
        with locked(self.base):
            _, previous = current(self.base)
            if previous and previous["status"] in PENDING:
                return STATES[previous["status"]]
            ident = str(uuid.uuid4())
            folder = self.base / ident
            folder.mkdir()
            frame = folder / "window.png"
            frame.write_bytes(png)
            request = folder / "request.json"
            state = {"id": ident, "thread": self.thread, "mode": mode,
                     "target": target, "expires": time.time() + LIFETIME, "status": "sending"}
            if geometry:
                state["look_region"] = geometry
            write_state(request, state)
            write_state(self.base / "current.json", {"id": ident})

        operation = ("你看一看。仅打开本帧，根据可见内容在本对话说明一个下一步，鼠标键盘由我使用。"
                     if mode == "look" else
                     "你来操作。用本帧选择一个明确的本地工具查看动作，在本对话先讲用途。"
                     "执行前用 guard 核对前台窗口和本轮授权，仅在一致时演示一次并目视核对结果。"
                     "看不清或目标改变就交还，不执行命令、不提交表单、不更改样本。")
        frame_label = "本轮真实窗口截图"
        if geometry:
            sw, sh = geometry["source"]
            x, y, w, h = geometry["rect"]
            frame_label = f"本轮局部截图（原窗 {sw}×{sh}，选区左上 {x},{y}，大小 {w}×{h}）"
            operation += "本帧只有已选区域，不推断框外内容；缺少线索时请我改选区域，不要自行再截整窗。"
        helper = Path(__file__).resolve()
        prompt = (f"我点击了视觉导师控件。{operation}\n"
                  f"本轮请求文件：{request}\n{frame_label}：{frame}\n"
                  f"先运行 py -3 \"{helper}\" claim \"{request}\"，仅在显示 OK 时用 view_image 看图。"
                  "只用可见窗口画面读题。结束时用同一工具的 finish 子命令交还。"
                  "重复、取消或过期的请求不操作。")
        try:
            run = subprocess.run([str(self.codex), "queue", "--thread", self.thread, "--message", prompt, "--resume"],
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=18,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            output = (run.stdout + run.stderr).lower()
            if run.returncode:
                status = "failed"
            else:
                status = "asleep" if any(x in output for x in ("warning", "could not resume", "failed to resume", "not resumed", "警告")) else "queued"
        except subprocess.TimeoutExpired:
            status = "unknown"
        except OSError:
            status = "failed"
        with locked(self.base):
            path, state = current(self.base)
            if path == request and state["status"] == "sending":
                state["status"] = status
                write_state(path, state)
            return STATES[state["status"]] if state else "由你操作"


def process(command, request):
    request = Path(request).resolve()
    base = request.parents[1]
    with locked(base):
        path, state = current(base)
        if path != request or not state:
            return False, "本轮已被替换"
        host_thread = os.environ.get("CODEX_THREAD_ID")
        if host_thread and host_thread != state["thread"]:
            return False, "请求属于另一条对话"
        status = state["status"]
        if command == "claim" and status in {"sending", "queued", "unknown", "asleep", "failed"}:
            state["status"] = "claimed"
        elif command == "guard" and status == "claimed" and state["mode"] == "act":
            if state.get("action_used"):
                return False, "本轮一步操作已领取"
            if not target_is_foreground(state["target"]):
                state["status"] = "cancelled"
                write_state(path, state)
                return False, "目标窗口已变化，继续由你操作"
            state["action_used"] = True
        elif command == "finish" and status == "claimed":
            state["status"] = "done"
        else:
            return False, STATES[status]
        write_state(path, state)
        if command == "claim" and state["mode"] == "look" and state.get("look_region"):
            return True, "look · 仅局部截图；缺少内容请用户改选，不要另截整窗。"
        return True, state["mode"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("pending", "claim", "guard", "finish"))
    parser.add_argument("request", type=Path, help="请求文件，或 pending 使用的会话记录根目录")
    args = parser.parse_args()
    if args.command == "pending":
        base = args.request.resolve() / str(uuid.UUID(os.environ["CODEX_THREAD_ID"]))
        if not base.is_dir():
            raise SystemExit("没有本轮请求")
        with locked(base):
            file, state = current(base)
            if not state or state["status"] not in PENDING:
                raise SystemExit("没有待处理的点击")
            print(file)
        raise SystemExit(0)
    success, result = process(args.command, args.request)
    print(("OK " if success else "STOP ") + result)
    raise SystemExit(0 if success else 1)
