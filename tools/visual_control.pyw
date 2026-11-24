"""Send one frame from a Windows practice window to the selected Codex chat."""

import argparse
import ctypes
from ctypes import wintypes
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from visual_requests import ControllerRelay, target_is_foreground


def capture_window():
    from PIL import ImageGrab

    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user.GetForegroundWindow()
    pid = wintypes.DWORD()
    if hwnd:
        user.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    if not pid.value or pid.value == os.getpid():
        raise ValueError("请在倒计时内切回要看的工具窗口。")
    title = ctypes.create_unicode_buffer(512)
    user.GetWindowTextW(wintypes.HWND(hwnd), title, len(title))
    window_class = ctypes.create_unicode_buffer(128)
    user.GetClassNameW(wintypes.HWND(hwnd), window_class, len(window_class))
    if not title.value or window_class.value in {"Progman", "WorkerW", "Shell_TrayWnd"}:
        raise ValueError("请选择一个有标题的工具窗口。")
    target = {"hwnd": hwnd, "pid": pid.value, "title": title.value}
    if not target_is_foreground(target):
        raise ValueError("窗口已发生变化，请重新选择。")
    with ImageGrab.grab(window=hwnd) as image, BytesIO() as output:
        if not target_is_foreground(target):
            raise ValueError("截图时窗口已变化，请重试。")
        image.save(output, "PNG")
        return output.getvalue(), target


def show(relay):
    root = tk.Tk()
    root.title("CTF 视觉导师")
    root.attributes("-topmost", True)
    body = ttk.Frame(root, padding=12)
    body.pack()
    notice = tk.StringVar(value="选一个动作，然后在两秒内切回工具窗口。")
    ttk.Label(body, textvariable=notice, wraplength=340).grid(row=0, column=0, columnspan=3, pady=6)
    pool = ThreadPoolExecutor(max_workers=1)
    timer = None
    sending = None
    last_status = None

    def capture_and_send(mode):
        nonlocal sending, timer
        timer = None
        try:
            frame, target = capture_window()
            sending = pool.submit(relay.submit, mode, frame, target)
            notice.set("正在发送所选窗口的一帧…")
        except (OSError, ValueError, TypeError, ImportError) as error:
            notice.set(str(error))

    def start(mode):
        nonlocal timer
        if timer is None and sending is None and not relay.status()[0]:
            timer = root.after(2000, capture_and_send, mode)
            notice.set("两秒后截取一帧，请切回要看的工具窗口。")

    def cancel():
        nonlocal timer
        if timer is not None:
            root.after_cancel(timer)
            timer = None
        notice.set(relay.cancel())

    look = ttk.Button(body, text="你看一看", command=lambda: start("look"))
    act = ttk.Button(body, text="你来操作", command=lambda: start("act"))
    back = ttk.Button(body, text="收回", command=cancel)
    for col, button in enumerate((look, act, back)):
        button.grid(row=1, column=col, padx=3, pady=3)

    def refresh():
        nonlocal sending, last_status
        if sending is not None and sending.done():
            try:
                notice.set(sending.result())
            except (OSError, ValueError) as error:
                notice.set(str(error))
            sending = None
        pending, message = relay.status()
        if timer is None and message != last_status and (pending or last_status is not None):
            notice.set(message)
        last_status = message
        busy = timer is not None or sending is not None or pending
        look.configure(state="disabled" if busy else "normal")
        act.configure(state="disabled" if busy else "normal")
        back.configure(state="normal" if timer is not None or pending else "disabled")
        root.after(250, refresh)

    def close():
        if sending is not None and not sending.done():
            # Submission can still be writing the request. Cancel after it becomes visible.
            if relay.status()[0]:
                relay.cancel()
            root.after(100, close)
            return
        cancel()
        pool.shutdown(wait=False)
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    refresh()
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thread", required=True, help="当前 Codex 对话 UUID")
    parser.add_argument("--session-dir", required=True, type=Path, help="存放本轮 PNG 与状态的目录")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("此控件需要 Windows。")
    show(ControllerRelay(args.session_dir, args.thread))
