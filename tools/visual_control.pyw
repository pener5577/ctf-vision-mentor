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
from look_region import LookRegion


def capture_window(region=None):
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
    if region is not None:
        region.check_target(target)  # Do not even grab an unrelated window for a bound look.
    if not target_is_foreground(target):
        raise ValueError("窗口已发生变化，请重新选择。")
    image = ImageGrab.grab(window=hwnd)
    if not target_is_foreground(target):
        image.close()
        raise ValueError("截图时窗口已变化，请重试。")
    return image, target  # Caller owns this local frame; calibration never persists it.


def png_bytes(image):
    with BytesIO() as output:
        image.save(output, "PNG")
        return output.getvalue()


def prepare_frame(mode, region):
    if mode not in ("look", "act") or (region is not None and mode != "look"):
        raise ValueError("固定区域仅用于「你看一看」。")
    image, target = capture_window(region)
    with image:
        if region is None:
            return png_bytes(image), target
        with region.crop(image, target) as crop:
            # PIL crops may retain source metadata (e.g. ICC or EXIF thumbnails).
            crop.info.clear()
            return png_bytes(crop), target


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
    refresh_timer = None
    restricted = tk.BooleanVar(value=False)
    region_status = tk.StringVar(value="当前看整窗")
    region = None
    choosing = False

    def change_restriction():
        nonlocal region
        region = None
        region_status.set("仅看局部：请先框选" if restricted.get() else "当前看整窗")

    def capture_and_send(mode, must_crop, active):
        nonlocal sending, timer, region, choosing
        timer = None
        try:
            if mode == "select":
                from look_region_ui import select_look_region
                choosing = True
                image, target = capture_window()
                with image:
                    rect = select_look_region(root, image)
                    if rect is not None:
                        region = LookRegion.bind(target, image.size, rect)
                        x, y, w, h = region.rect
                        region_status.set(f"仅看 {w}×{h} · 左上 ({x}, {y})")
                notice.set("框选已确认；下次只发送此区域的新画面。" if region else "已取消框选；本轮未发送。")
                return
            if must_crop and (active is None or mode != "look"):
                raise ValueError("仅看局部时请先框选，再点「你看一看」。")
            frame, target = prepare_frame(mode, active)
            sending = pool.submit(relay.submit, mode, frame, target, look_region=active)
            notice.set("正在发送选区的一帧…" if active else "正在发送所选窗口的一帧…")
        except (OSError, ValueError, TypeError, ImportError, tk.TclError) as error:
            if must_crop:
                region = None
                region_status.set("仅看局部：请重新框选")
            notice.set(str(error))
        finally:
            choosing = False

    def start(mode):
        nonlocal timer, region
        if timer is None and sending is None and not choosing and not relay.status()[0]:
            if mode == "select":
                restricted.set(True)
                region = None
                region_status.set("仅看局部：等待框选")
            elif restricted.get() and (mode != "look" or region is None):
                notice.set("请先框选；仅看局部时不会发送整窗或操作桌面。")
                return
            must_crop = restricted.get()
            # Bind the scope at click time, not after the countdown or a later UI refresh.
            timer = root.after(2000, capture_and_send, mode, must_crop, region if must_crop else None)
            for control in (only, select, look, act):
                control.configure(state="disabled")
            notice.set("请在两秒内切回工具窗口。框选仅在本机预览，不发送。" if mode == "select" else
                       "两秒后截取一帧，请切回要看的工具窗口。")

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
    only = ttk.Checkbutton(body, text="只看固定区域", variable=restricted, command=change_restriction)
    only.grid(row=2, column=0, sticky="w")
    select = ttk.Button(body, text="框选 / 重选…", command=lambda: start("select"))
    select.grid(row=2, column=1, columnspan=2, sticky="ew", padx=3)
    ttk.Label(body, textvariable=region_status).grid(row=3, column=0, columnspan=3, sticky="w")

    def refresh():
        nonlocal sending, last_status, refresh_timer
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
        busy = timer is not None or sending is not None or pending or choosing
        look.configure(state="disabled" if busy or (restricted.get() and region is None) else "normal")
        act.configure(state="disabled" if busy or restricted.get() else "normal")
        only.configure(state="disabled" if busy else "normal")
        select.configure(state="disabled" if busy else "normal")
        back.configure(state="normal" if timer is not None or pending else "disabled")
        refresh_timer = root.after(250, refresh)

    def close():
        if sending is not None and not sending.done():
            # Submission can still be writing the request. Cancel after it becomes visible.
            if relay.status()[0]:
                relay.cancel()
            root.after(100, close)
            return
        cancel()
        if refresh_timer is not None:
            root.after_cancel(refresh_timer)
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
