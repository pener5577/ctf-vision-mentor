"""Native, per-user path preferences. No configuration is exposed to the web server."""
import os
from copy import deepcopy
from pathlib import Path

import user_paths as prefs
from tools.mentor_tk_theme import apply_theme, style_combo_popup


SUGGESTED_NAMES = ("010 Editor", "Audacity", "CyberChef", "JADX GUI", "VS Code", "Wireshark", "WinHex")
TITLE = "我的路径设置"


def _open_directory(value):
    # Validate again at the instant of use. Do not hand the configured file,
    # a command line, a URI or a shortcut to the shell.
    folder = prefs.check_path(value, "directory")
    os.startfile(str(folder), "open")


def open_practice_folder():
    try:
        folder = prefs.load_settings()["practice_dir"]
        if not folder:
            return "还没有个人练习目录。请先在「我的路径设置」中选择并保存。"
        _open_directory(folder)
        return "已打开个人练习目录；请选择要带入工作台的材料。"
    except (prefs.PathSettingsError, OSError):
        return "未能打开个人练习目录。请在「我的路径设置」中核对或重新选择。"


class PathSettingsDialog:
    """Edit in memory; Cancel and the window close button discard pending edits."""
    def __init__(self, owner, notify=lambda _: None):
        import tkinter as tk
        from tkinter import ttk
        self.notify = notify
        self.win = w = tk.Toplevel(owner)
        w.title(TITLE)
        apply_theme(w)
        # The WebView2 main form is owned by another process; its Tk helper is withdrawn.
        if owner.state() != "withdrawn":
            w.transient(owner)
        w.resizable(True, True)
        w.columnconfigure(0, weight=1)
        self.broken = False
        try:
            self.draft = prefs.load_settings()
        except (prefs.PathSettingsError, OSError):
            self.draft = prefs.default_settings()
            self.broken = True
        self.baseline = deepcopy(self.draft)

        body = ttk.Frame(w, padding=16)
        body.grid(column=0, row=0, sticky="nsew", padx=9, pady=9)
        body.columnconfigure(0, weight=1)
        ttk.Label(body, text="我的路径设置", style="Brand.TLabel", font=("Microsoft YaHei UI", 14, "bold")).grid(sticky="w")
        ttk.Label(body, wraplength=505, style="Hint.TLabel", text="只保存到当前系统账户，不发给工作台或模型。导出文件时可另选保存位置。").grid(sticky="w", pady=(3, 9))

        practice = ttk.LabelFrame(body, text="个人练习目录", padding=(10, 7))
        practice.grid(sticky="ew")
        practice.columnconfigure(0, weight=1)
        self.folder = tk.StringVar(w, self.draft["practice_dir"])
        ttk.Entry(practice, textvariable=self.folder, width=56, state="readonly").grid(row=0, column=0, sticky="ew")
        self.choose_dir = ttk.Button(practice, text="选择目录…", command=self.choose_practice)
        self.choose_dir.grid(row=0, column=1, padx=(5, 3))
        self.clear_dir = ttk.Button(practice, text="清除目录", command=lambda: self.set_practice(""))
        self.clear_dir.grid(row=0, column=2)
        ttk.Label(practice, text="保存后可从启动器直接打开此目录；不会移动示例或个人文件。").grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))

        tools = ttk.LabelFrame(body, text="我的工具位置", padding=(10, 7))
        tools.grid(sticky="ew", pady=(8, 0))
        tools.columnconfigure(1, weight=1)
        self.alias = tk.StringVar(w)
        self.path = tk.StringVar(w)
        ttk.Label(tools, text="工具名称").grid(row=0, column=0, sticky="w")
        self.names = ttk.Combobox(tools, textvariable=self.alias, width=34)
        self.names.configure(postcommand=lambda: style_combo_popup(self.names))
        self.names.grid(row=0, column=1, sticky="ew", padx=(8, 2))
        ttk.Label(tools, text="可选择或输入新名称").grid(row=0, column=2, sticky="w", padx=4)
        ttk.Label(tools, text="本机文件").grid(row=1, column=0, sticky="w", pady=(5, 0))
        ttk.Entry(tools, textvariable=self.path, state="readonly").grid(row=1, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=(5, 0))
        row = ttk.Frame(tools)
        row.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 1))
        self.choose_file = ttk.Button(row, text="选择工具文件…", command=self.choose_tool)
        self.choose_file.pack(side="left")
        self.open_parent = ttk.Button(row, text="打开所在目录", command=self.locate_tool)
        self.open_parent.pack(side="left", padx=5)
        self.remove_tool = ttk.Button(row, text="移除此工具位置", command=self.clear_tool)
        self.remove_tool.pack(side="left")
        ttk.Label(tools, text="只登记和定位本机文件，不安装或运行工具。").grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 0))

        self.status = tk.StringVar(w)
        ttk.Label(body, textvariable=self.status, wraplength=500).grid(sticky="w", pady=(9, 5))
        actions = ttk.Frame(body)
        actions.grid(sticky="ew")
        ttk.Button(actions, text="重置已存设置…", command=self.reset).pack(side="left")
        self.save_button = ttk.Button(actions, text="保存设置", style="Primary.TButton", command=self.save)
        self.save_button.pack(side="right")
        ttk.Button(actions, text="取消", command=self.cancel).pack(side="right", padx=5)
        self.alias.trace_add("write", lambda *_: self.sync_tool())
        self.refresh()
        self.status.set("设置无法读取；如需重新配置，请先重置。原文件未被修改。" if self.broken else
                        "选择或清除后点「保存设置」。取消不修改已存设置。")
        w.protocol("WM_DELETE_WINDOW", self.cancel)
        w.bind("<Escape>", lambda _: self.cancel())
        w.grab_set()

    def refresh(self):
        configured = tuple(sorted(self.draft["tools"], key=str.casefold))
        self.names.configure(values=tuple(dict.fromkeys((*configured, *SUGGESTED_NAMES))))
        if not self.alias.get():
            self.alias.set(next(iter(configured), SUGGESTED_NAMES[0]))
        for control in (self.choose_dir, self.choose_file, self.names, self.save_button):
            control.state(["disabled" if self.broken else "!disabled"])
        self.folder.set(self.draft["practice_dir"])
        self.clear_dir.state(["!disabled" if self.folder.get() and not self.broken else "disabled"])
        self.sync_tool()

    def sync_tool(self):
        self.path.set(self.draft["tools"].get(self.tool_name(), ""))
        for control in (self.open_parent, self.remove_tool):
            control.state(["!disabled" if self.path.get() and not self.broken else "disabled"])

    def tool_name(self):
        name = self.alias.get().strip()
        return next((k for k in self.draft["tools"] if k.casefold() == name.casefold()), name)

    def set_practice(self, value):
        if self.broken:
            return
        try:
            self.draft["practice_dir"] = prefs.check_path(value, "directory") if value else ""
        except prefs.PathSettingsError as exc:
            self.status.set(str(exc))
            return
        self.refresh()
        self.status.set("练习目录已修改，点「保存设置」生效。")

    def choose_practice(self):
        from tkinter import filedialog
        selected = filedialog.askdirectory(parent=self.win, title="选择本机的个人练习目录", mustexist=True)
        if selected:
            self.set_practice(selected)

    def choose_tool(self):
        from tkinter import filedialog
        name = self.tool_name()
        if self.broken:
            return
        if not name:
            self.status.set("请先选择或输入工具名称。")
            self.names.focus_set()
            return
        selected = filedialog.askopenfilename(parent=self.win, title="选择已安装工具的本机文件（不会运行）")
        if not selected:
            return
        try:
            self.draft["tools"][name] = prefs.check_path(selected, "file")
        except prefs.PathSettingsError as exc:
            self.status.set(str(exc))
            return
        self.refresh()
        self.status.set("工具位置已修改，点「保存设置」生效。")

    def clear_tool(self):
        if not self.broken:
            self.draft["tools"].pop(self.tool_name(), None)
            self.refresh()
            self.status.set("已移除此位置，点「保存设置」生效；工具文件不会被删除。")

    def locate_tool(self):
        try:
            value = prefs.check_path(self.path.get(), "file")
            _open_directory(str(Path(value).parent))
        except (prefs.PathSettingsError, OSError):
            self.status.set("找不到此本机文件或无法打开目录。请重新选择工具文件。")
        else:
            self.status.set("已打开工具所在目录，未启动工具。")

    def save(self):
        if self.broken:
            return
        try:
            if prefs.load_settings() != self.baseline:
                self.status.set("路径设置已在其他窗口更改。请取消并重新打开，以免覆盖对方的修改。")
                return
            prefs.save_settings(self.draft)
        except (prefs.PathSettingsError, OSError) as exc:
            self.status.set(str(exc) if isinstance(exc, prefs.PathSettingsError) else "保存失败，请检查当前账户的目录权限。")
            return
        self.notify("我的路径设置已保存。")
        self.win.destroy()

    def reset(self):
        from tkinter import messagebox
        if not messagebox.askyesno(TITLE, "立即清除当前账户已保存的全部路径并丢弃未保存的更改？不会删除工具、练习目录或其中的文件。",
                                   parent=self.win, default="no"):
            return
        try:
            prefs.reset_settings()
        except (prefs.PathSettingsError, OSError):
            self.status.set("无法重置设置，请检查当前账户的目录权限。")
            return
        self.broken = False
        self.draft = prefs.default_settings()
        self.baseline = deepcopy(self.draft)
        self.alias.set("")
        self.refresh()
        self.status.set("已清除本账户保存的路径；可重新选择后保存。")
        self.notify("我的路径设置已重置，未删除任何练习或工具文件。")

    def cancel(self):
        self.win.destroy()
