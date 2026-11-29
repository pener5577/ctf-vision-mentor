"""One ttk palette for the launcher, its settings, and the standalone visual control."""
import sys
from pathlib import Path


THEME = "mentor-workbench"
CANVAS, PANEL, FIELD = "#10191f", "#18262d", "#111d24"
TEXT, MUTED, ACCENT, FOCUS = "#eff4f1", "#afc0c3", "#94ddcf", "#f2c083"
INK, BORDER, CONTROL, DISABLED = "#152b2a", "#62777f", "#23363e", "#a0adb0"
APP_ICON = Path(__file__).resolve().parents[1] / "web" / "mentor-mark.png"


def _set_app_icon(root):
    """Use the bundled mark for this Tk interpreter, independent of the working directory."""
    from tkinter import PhotoImage, TclError

    if hasattr(root, "_mentor_app_icon"):
        return
    try:
        icon = PhotoImage(master=root, file=str(APP_ICON))
        root.iconphoto(True, icon)  # Also sets the default for child windows.
    except (OSError, TclError):
        return  # Optional branding must not prevent access to one's settings.
    root._mentor_app_icon = icon  # Tk images need a live Python reference.


def system_contrast():
    """Respect Windows contrast themes. Never change the OS setting."""
    if sys.platform != "win32":
        return False
    import ctypes as c
    from ctypes import wintypes as w

    class Contrast(c.Structure):
        _fields_ = [("cbSize", w.UINT), ("dwFlags", w.DWORD), ("lpszDefaultScheme", w.LPWSTR)]
    info = Contrast()
    info.cbSize = c.sizeof(info)
    try:
        ok = c.windll.user32.SystemParametersInfoW(0x0042, info.cbSize, c.byref(info), 0)
        return not ok or bool(info.dwFlags & 1)
    except (AttributeError, OSError):
        return True


def apply_theme(window):
    """Apply only within this Tcl interpreter; keep native dialogs and named fonts."""
    from tkinter import ttk

    root = window._root()
    _set_app_icon(root)
    style = ttk.Style(window)
    if not hasattr(root, "_mentor_native_theme"):
        root._mentor_native_theme = style.theme_use()
        root._mentor_native_bg = root.cget("background")
    if system_contrast() or "clam" not in style.theme_names():
        if style.theme_use() == THEME:
            style.theme_use(root._mentor_native_theme)
            root.configure(background=root._mentor_native_bg)
        window.configure(background=root._mentor_native_bg)
        return False
    if THEME not in style.theme_names():
        style.theme_create(THEME, parent="clam")
    if style.theme_use() != THEME:
        style.theme_use(THEME)
        style.configure(".", background=PANEL, foreground=TEXT, font="TkDefaultFont",
                        bordercolor=BORDER, darkcolor=PANEL, lightcolor=PANEL, focuscolor=FOCUS)
        style.configure("TLabel", background=PANEL, foreground=TEXT)
        style.configure("Hint.TLabel", foreground=MUTED)
        style.configure("Brand.TLabel", foreground=ACCENT)
        style.configure("Notice.TLabel", foreground=FOCUS)
        style.configure("TLabelframe", background=PANEL, bordercolor=BORDER, relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background=PANEL, foreground=ACCENT)
        for name, normal, hover, pressed, text in (
            ("TButton", CONTROL, "#304953", "#293e45", TEXT),
            ("Primary.TButton", ACCENT, "#abe9db", "#80cabb", INK),
        ):
            style.configure(name, background=normal, foreground=text, padding=(9, 5), borderwidth=2,
                            lightcolor=normal, darkcolor=normal, bordercolor=BORDER, focuscolor=FOCUS)
            fills = [("disabled", PANEL), ("pressed", pressed), ("active", hover)]
            style.map(name, background=fills, lightcolor=fills, darkcolor=fills,
                      foreground=[("disabled", DISABLED), ("!disabled", text)],
                      bordercolor=[("disabled", "#3b4c54"), ("focus", FOCUS), ("active", MUTED)])
        for widget in ("TEntry", "TCombobox"):
            style.configure(widget, fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT,
                            selectbackground=ACCENT, selectforeground=INK, background=CONTROL,
                            arrowcolor=TEXT, padding=4, borderwidth=2)
            style.map(widget, fieldbackground=[("disabled", PANEL), ("readonly", FIELD), ("!disabled", FIELD)],
                      foreground=[("disabled", DISABLED), ("!disabled", TEXT)],
                      bordercolor=[("focus", FOCUS), ("!focus", BORDER)],
                      lightcolor=[("focus", FOCUS), ("!focus", FIELD)],
                      darkcolor=[("focus", FOCUS), ("!focus", FIELD)],
                      arrowcolor=[("disabled", DISABLED), ("!disabled", TEXT)])
    window.configure(background=CANVAS)
    return True


def style_combo_popup(combo):
    """Color the Tk list only, without replacing the native file or message dialogs."""
    from tkinter import TclError, ttk
    if ttk.Style(combo).theme_use() == THEME:
        try:
            pop = combo.tk.call("ttk::combobox::PopdownWindow", str(combo))
            box = f"{pop}.f.l"
            if combo.tk.call("winfo", "exists", box):
                combo.tk.call(box, "configure", "-background", FIELD, "-foreground", TEXT,
                              "-selectbackground", ACCENT, "-selectforeground", INK)
        except TclError:
            # Tk ports without a Tk listbox have their own readable native popup.
            pass
