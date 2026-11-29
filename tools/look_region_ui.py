"""Select window-relative pixels on an in-memory reference frame; never capture or send."""

import tkinter as tk
from tkinter import ttk


def _rect(values, width, height):
    """Validate half-open pixel bounds, shared by numeric entry and pointer selection."""
    try:
        x, y, w, h = (int(s) for s in values)
    except (TypeError, ValueError):
        return None
    if min(x, y) < 0 or min(w, h) < 1 or x + w > width or y + h > height:
        return None
    return x, y, w, h


def _fit(w, h, limit_w, limit_h):
    scale = min(1, limit_w / w, limit_h / h)
    return max(1, round(w * scale)), max(1, round(h * scale))


def select_look_region(parent, image):
    """Show a local modal calibration dialog; return (x,y,width,height) or None.

    All returned numbers refer to the input image, not the scaled preview or desktop.
    The caller owns the image and must separately request any subsequent capture.
    """
    from PIL import Image, ImageTk

    width, height = image.size
    if min(width, height) < 1:
        raise ValueError("窗口画面为空，不能选择区域。")
    dialog = tk.Toplevel(parent)
    dialog.withdraw()
    dialog.title("固定观察区域 · 本地校准")
    if parent.winfo_viewable():
        dialog.transient(parent)
    result = None
    try:
        panel = ttk.Frame(dialog, padding=8)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="拖选要给 AI 看的部分，或输入原图像素坐标。此时不发送图片。",
                  wraplength=max(180, min(600, parent.winfo_screenwidth() - 72))).pack(anchor="w")
        # With no border or padding the canvas (0, 0) is exactly the image's top-left.
        canvas = tk.Canvas(panel, name="source", width=1, height=1, borderwidth=0,
                           highlightthickness=0, cursor="crosshair")
        canvas.pack(anchor="w", pady=(4, 0))
        fields = ttk.Frame(panel)
        fields.pack(anchor="w", pady=3)
        values = [tk.StringVar(master=dialog) for _ in range(4)]
        entries = []
        for i, (label, var) in enumerate(zip(("左 X", "上 Y", "宽", "高"), values)):
            ttk.Label(fields, text=label).grid(row=0, column=i, sticky="w")
            entry = ttk.Entry(fields, textvariable=var, width=8)
            entry.grid(row=1, column=i, padx=(0, 4))
            entries.append(entry)
        status = tk.StringVar(master=dialog)
        ttk.Label(panel, textvariable=status, wraplength=max(180, min(600, parent.winfo_screenwidth() - 72))).pack(anchor="w")
        sample_slot = tk.Canvas(panel, width=1, height=1, borderwidth=0,
                                highlightthickness=0, background="#182027")
        sample_slot.pack(anchor="w", pady=2)
        controls = ttk.Frame(panel)
        controls.pack(anchor="e")

        def selection():
            return _rect((v.get() for v in values), width, height)

        def confirm():
            nonlocal result
            current = selection()
            if current is not None:
                result = current
                dialog.destroy()

        accept = ttk.Button(controls, text="确认选区", command=confirm)
        accept.pack(side="left", padx=4)
        ttk.Button(controls, text="取消", command=dialog.destroy).pack(side="left")
        status.set(f"原图 {width}×{height}；请选择窗口内的有效区域。")
        dialog.update_idletasks()
        screen_w, screen_h = parent.winfo_screenwidth(), parent.winfo_screenheight()
        # Reserve room for the form, window chrome and crop preview before fitting the source.
        max_w = max(1, min(880, screen_w - 64))
        preview_h = max(20, min(76, screen_h // 10))
        max_h = max(1, min(520, screen_h - dialog.winfo_reqheight() - preview_h - 120))
        cw, ch = _fit(width, height, max_w, max_h)
        photo = ImageTk.PhotoImage(image.resize((cw, ch), Image.Resampling.BILINEAR), master=dialog)
        canvas.configure(width=cw, height=ch)
        canvas.create_image(0, 0, anchor="nw", image=photo)
        # Reserve the sample's dimensions so dragging does not move the dialog/buttons.
        preview_w = min(440, max_w)
        sample_slot.configure(width=preview_w, height=preview_h)
        sample_id = sample_slot.create_image(0, 0, anchor="nw")
        crop_photo = None
        pending = None

        def redraw():
            nonlocal crop_photo, pending
            pending = None
            selected = selection()
            canvas.delete("bounds")
            accept.state(["!disabled"] if selected else ["disabled"])
            if not selected:
                sample_slot.itemconfigure(sample_id, image="")
                crop_photo = None
                status.set(f"原图 {width}×{height}；请选择窗口内的有效区域。")
                return
            x, y, w, h = selected
            left, top = x * cw / width, y * ch / height
            right, bottom = (x + w) * cw / width, (y + h) * ch / height
            canvas.create_rectangle(left, top, right, bottom, outline="black", width=3, tags="bounds")
            canvas.create_rectangle(left, top, right, bottom, outline="#58ffe2", width=1, tags="bounds")
            # Resize directly from the requested source box. Never allocate a second full frame.
            size = _fit(w, h, preview_w, preview_h)
            cropped = image.resize(size, Image.Resampling.BILINEAR, box=(x, y, x + w, y + h))
            crop_photo = ImageTk.PhotoImage(cropped, master=dialog)
            sample_slot.itemconfigure(sample_id, image=crop_photo)
            status.set(f"下方仅预览选区；原图 {width}×{height} → 发送 {w}×{h} 像素。")

        def queue_redraw(*_):
            nonlocal pending
            if pending is None:
                pending = dialog.after_idle(redraw)

        def point(event):
            return (round(min(cw, max(0, event.x)) * width / cw),
                    round(min(ch, max(0, event.y)) * height / ch))

        start = None

        def drag(event):
            if start is None:
                return
            x, y = point(event)
            for v, n in zip(values, (min(start[0], x), min(start[1], y),
                                     abs(x - start[0]), abs(y - start[1]))):
                v.set(str(n))

        def press(event):
            nonlocal start
            start = point(event)
            drag(event)

        def release(event):
            nonlocal start
            drag(event)
            start = None

        for v in values:
            v.trace_add("write", queue_redraw)
        canvas.bind("<ButtonPress-1>", press)
        canvas.bind("<B1-Motion>", drag)
        canvas.bind("<ButtonRelease-1>", release)
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        redraw()
        dialog.resizable(False, False)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.deiconify()
        dialog.wait_visibility()
        dialog.grab_set()
        entries[0].focus_set()
        dialog.wait_window()
        return result
    finally:
        if dialog.winfo_exists():
            dialog.destroy()
