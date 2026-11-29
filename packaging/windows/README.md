# 构建 Windows x64 发行版

用户直接下载发布附件即可；以下仅供需要从源码构建或验收的维护者使用。安装程序默认以当前用户运行，不注册后台服务、不设置开机启动。

## 环境与构建

v0.5.2 的实际构建环境：Windows x64、官方 CPython **3.14.8**（包含 Tk）、PyInstaller **6.22.3**、Inno Setup **6.7.4**。可从 [Python](https://www.python.org/downloads/windows/) 和 [Inno Setup](https://jrsoftware.org/isdl.php) 获取。请使用独立的 Python 环境，不要在带有个人配置或自定义打包 hook 的环境中构建发行版。

从仓库根目录的 PowerShell 运行：

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3
.\packaging\windows\build.ps1 -Version 0.5.2 -PythonExe '.\.venv\Scripts\python.exe' -IsccPath 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
```

`-IsccPath` 应改为自己的编译器位置。默认输出目录是 `dist\windows\v0.5.2`；为防止覆盖旧版文件，目录必须为空，也可以用 `-OutputDir` 指定新的空目录。脚本会检查 GUI 可执行文件的架构、运行打包后的离线自检、检查 ZIP 完整性并写出两项 SHA-256。

## 验收用户实际下载的文件

在**未提权**的 Windows 桌面会话中运行。不需要模型密钥、Python 之外的测试依赖或外网。脚本会拒绝覆盖当前用户已有的该产品安装；这种情况下请换用干净的测试账户。

```powershell
$out = 'dist\windows\v0.5.2'
py -3.12 -B -X utf8 tests/windows_distribution_smoke.py --require-standard-user --portable "$out\ctf-vision-mentor-v0.5.2-windows-x64-portable.zip" --installer "$out\ctf-vision-mentor-v0.5.2-windows-x64-setup.exe"
Get-Content "$out\SHA256SUMS.txt"
Get-FileHash "$out\ctf-vision-mentor-v0.5.2-windows-x64-*" -Algorithm SHA256
```

验收在临时目录运行两份启动器，不给它们 Python/Node 的 PATH 或模型配置；检查 Tk 窗口、回环 HTTP、PNG 样本、步骤转换，以及关闭后端口是否释放。安装测试另外检查当前用户的快捷方式、卸载记录、安装文件清理以及自建笔记不被删除。若要保留窗口截图，可附加 `--screenshot 输出.png`；仅此项需要测试环境安装 Pillow。

包中包括网页、应用运行时、练习样本、示例 WP 和第三方许可，不包括 Node、Pi 的可选依赖、模型密钥或完整开发仓库。此构建流程不对程序签名；SHA-256 用来对照发布文件，并非代码签名。
