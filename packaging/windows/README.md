# 构建 Windows x64 发行版

用户直接下载发布附件即可；以下仅供需要从源码构建或验收的维护者使用。安装程序默认以当前用户运行，不注册后台服务、不设置开机启动。

## 环境与构建

桌面版需要 Windows x64、CPython 3.12 或 3.14（包含 Tk）、PyInstaller、Inno Setup 6.7.4+、.NET Framework 4.6.2+ 及微软 WebView2 Runtime。只在构建时从 NuGet 下载固定版本的 WebView2 SDK 并验证 SHA-256；离线构建可将 `MENTOR_WEBVIEW2_NUPKG` 设置为同一包的路径。不会把编译器、开发设置或整个浏览器打进安装包。

从仓库根目录的 PowerShell 运行：

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3
.\packaging\windows\build.ps1 -Version 0.8.0 -PythonExe '.\.venv\Scripts\python.exe' -IsccPath 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
```

`-IsccPath` 应改为自己的编译器位置。默认输出目录是 `dist\windows\v0.8.0`，必须为空。脚本会用已打包的窗口加载实际工作台，验证「WP 复现」能响应，再检查 ZIP 并写出 SHA-256。开发时可不打包：先运行 `python packaging/windows/desktop_host_build.py build/desktop-host`，再运行 `python windows_launcher.py`。如需旧版的浏览器服务控制面板，可显式传入 `--no-browser`。

## 验收用户实际下载的文件

在**未提权**的 Windows 桌面会话中运行。不需要模型密钥、Python 之外的测试依赖或外网。脚本会拒绝覆盖当前用户已有的该产品安装；这种情况下请换用干净的测试账户。

```powershell
$out = 'dist\windows\v0.8.0'
py -3.12 -B -X utf8 tests/windows_distribution_smoke.py --require-standard-user --portable "$out\ctf-vision-mentor-v0.8.0-windows-x64-portable.zip" --installer "$out\ctf-vision-mentor-v0.8.0-windows-x64-setup.exe"
Get-Content "$out\SHA256SUMS.txt"
Get-FileHash "$out\ctf-vision-mentor-v0.8.0-windows-x64-*" -Algorithm SHA256
```

验收在临时目录运行发行版，不给它 Python/Node 的 PATH 或模型配置。默认模式检查实际 WinForms 主窗口及其进程路径，并确认没有弹出 Tk 启动器；另测显式兼容模式。两种模式均验证回环 HTTP、PNG 样本、步骤转换，以及关闭后端口是否释放。安装测试还检查快捷方式、卸载记录和用户笔记保留。加 `--desktop-screenshot 输出.png` 可保存实际桌面客户区；`--screenshot` 则保存旧控制面板，两项都需 Pillow。

包中包括网页、应用运行时、练习样本、示例 WP 和第三方许可，不包括 Node、Pi 的可选依赖、模型密钥或完整开发仓库。此构建流程不对程序签名；SHA-256 用来对照发布文件，并非代码签名。

固定选区与去重的独立 Chromium 回归脚本见[项目维护说明](../../README.md#维护与验证)。它们检查实际发出的单张裁图、框外变化不重发以及 WP 图片一致性，不调用真实模型。独立 Codex 浮窗另从源码运行，不是 Windows 桌面发行包的主程序。
