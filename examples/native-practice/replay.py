"""在本机 Windows 应用中逐步核对项目自带的样本。"""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


FILES = Path(__file__).resolve().parents[2] / "web" / "practice" / "files"
# 安装目录变量、Program Files 下的子目录、程序相对路径、样本及观察事项。
LESSONS = {
    "7zip": (
        "SEVENZIP_ROOT", "7-Zip", "7zFM.exe", "mentor.zip",
        "看压缩包根目录和底部项目数，核对是否只有 mentor.txt 一个条目。",
        "沿 mentor.txt 这一行读「大小」列。这个练习文件的原始大小是 43 字节。",
    ),
    "tweakpng": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/upD/tweakpng-1.4.6/tweakpng.exe", "mentor.png",
        "从上往下读 PNG 数据块的类型，核对 IHDR、IDAT、IEND 的顺序。",
        "找到 IHDR 行，查看宽和高。和样本的 32 × 16 像素对照。",
    ),
    "wireshark": (
        "WIRESHARK_ROOT", "Wireshark", "Wireshark.exe", "mentor.pcap",
        "查看显示过滤栏和包列表。过滤条件是 udp.dstport == 4242，样本应显示第 1 帧。",
        "读所选包的 UDP 源端口和目的端口，和样本的 40000 → 4242 对照。",
    ),
    "rehex": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/newUP/rehex/rehex.exe", "mentor.txt",
        "沿右侧字符区寻找 MENTOR-OK。遇到换行就接着读下一行，确认完整标记。",
        "以每一行左侧的偏移为起点，数到标记的首字节 4D，核对它是否位于 0x20。",
    ),
    "jadx": (
        "JADX_ROOT", "jadx-1.5.6", "jre/bin/javaw.exe", "mentor-bytecode.jar",
        "沿源代码树查找 practice 包内的 Marker 类，核对右侧打开的类名。",
        "找到静态方法 label()，阅读 return 行，核对它返回的字符串是否为 MENTOR-OK。",
    ),
    "010-width": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/misc/edit010/AppData/010Editor.exe", "mentor.png",
        "看 0x10 处选中的四个字节。按大端读取 00 00 00 20，核对宽度是否为 32 像素。",
        "沿同一行读 0x14 处紧随的四个字节。按大端读取 00 00 00 10，核对高度是否为 16 像素。",
    ),
    "ctf-neta": (
        "CTF_NETA_ROOT", "CTF-NetA-V2", "CTF-NetA.exe", "mentor.pcap",
        "在启动器点「一键启动」，等待 CTF-NetA 主程序出现。",
        "在主程序的「流量分析 → 输入控制」中点「选择文件」，选取练习样本 {sample}。",
        "点「统计 → 统计 IP会话信息」，找到 IPv4 Endpoints 表。",
        "读 192.0.2.10 的 Tx 和 198.51.100.20 的 Rx，分别核对 1 包、60 字节。"
        "两端的 Packets 都应为 1，表示同一个 UDP 包分别计入了发送端和接收端。",
    ),
    "winmerge": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/WinMerge/WinMergeU.exe", "mentor.txt",
        "查看差异计数，逐行对照左侧 mentor.txt 与右侧 mentor-revised.txt，找到唯一一处差异。",
        "读出左边的 MENTOR-OK 和右边的 MENTOR-GO，核对改变的位置。",
    ),
    "audacity": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/misc/audacity-win-3.6.4-64bit/Audacity.exe",
        "mentor-tone.wav", "从左往右看音轨，找到中间连续的波形与两端的静音段。",
        "对照上方时间标尺，核对中间的音调从约 0.25 秒持续到 0.75 秒。",
        "点击「选择 → 全部」，选中完整音轨。",
        "点击「分析 → 绘制频谱」，等待频谱窗口显示图形。",
        "将指针移到主峰附近，读峰值栏。本次样本的参考读数为 1000 Hz（B5）、−8.8 dB。",
    ),
    "stegsolve": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/StegSolve.jar", "mentor-checker.png",
        "在 StegSolve 的 File 菜单点 Open，在文件对话框选择 {sample}。",
        "在 Normal Image 视图辨认八列四行的蓝橙棋盘格。",
        "点击一次 >，读模式栏的 Colour Inversion (Xor)。",
        "点击一次 >，在 Alpha plane 7 核对图像区域是否全白。",
        *(f"点击一次 >，核对模式栏是否变为 Alpha plane {bit}。" for bit in range(6, -1, -1)),
        "点击一次 >，在 Red plane 7 观察黑白棋盘，核对左上格是否为黑色。",
    ),
    "imhex": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/imhex-1.35.3-Windows-Portable-x86_64/imhex-gui.exe",
        "mentor.png", "从偏移 0 开始读八个字节，核对 PNG 签名 89 50 4E 47 0D 0A 1A 0A。",
        "查看格式识别提示中的两个候选模式文件名，核对 png.hexpat 和 png2.hexpat。",
    ),
    "lovelyspark": (
        "LOVELYSPARK_ROOT", "Lovelymem_1113/LovelymemLuxe", "lovelyspark.exe", "mentor.pcap",
        "在主界面点击「选择文件」。",
        "在文件对话框中打开本项目的 {sample}。首次导入会出现「深度分析」配置页。"
        "若已显示上次结果，可按 Enter 跳过配置提示，从「数据包 1」继续；若要重新配置本练习，"
        "可在结果页手动点击「清除结果并返回分析配置页」。",
        "点击「一键取消全部」，清空已有的分析选项。",
        "在「基础网络与交换路由」勾选 UDP，核对选项计数为 1/138。",
        "点击「开始分析」，等待显示这个样本的结果。",
        "打开「数据包 1」，查看包列表的 1/1 packets。",
        "单击唯一的 UDP 行，读出源端点 192.0.2.10:40000 和目的端点 198.51.100.20:4242。",
        "核对帧长 60 字节和 Len=9。在右下 Hex Dump 的字符区把 MENTOR 与下一行的 -OK 连起来。"
        "左下 Data → ASCII Preview 也可一次读出 MENTOR-OK。",
    ),
    "rviewer": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/R-Studio/App/RStudio/R-Viewer.exe", "mentor-checker.png",
        "看原图。横向八列、纵向四行，左上角是蓝色。",
        "看状态栏。样本尺寸为 256 × 128，显示深度为 32 bits。",
        "点击工具栏的顺时针旋转箭头一次。核对棋盘变成四列八行，左上角变为橙色。",
    ),
    "resource-hacker": (
        "RESOURCE_HACKER_ROOT", "one_fox/tools/gui_other/rqed/tools", "ResourceHacker.exe", "mentor-string.res",
        "展开左侧 String Table，找到 1 : 1033。",
        "选中 1 : 1033，在 Editor View 中读出 LANGUAGE LANG_ENGLISH, SUBLANG_ENGLISH_US。",
        "阅读 Editor View 第 4 行，核对字符串 ID 为 1、内容为 MENTOR-OK。",
    ),
    "peid": (
        "CTFTOOLS_ROOT", "CTFtools_all", "7z.dist/libdll/upD/PEiD/PEID.EXE", "mentor-dotnet.pe",
        "在 PEiD 主窗口核对 PEiDScan 的识别结果 Microsoft Visual C# / Basic .NET。",
        "读入口点 000022FE、EP 段 .text 和文件偏移 000004FE，区分入口点相对虚拟地址与磁盘偏移。",
        "点「扩展信息」，在弹窗核对「检测为」与主窗口一致，扫描模式是「普通」。",
    ),
    "trae": (
        "TRAE_ROOT", "Trae CN", "Trae CN.exe", "mentor-length.py",
        "如果看到「IDE 偏好设置」，可点「跳过」。在右侧编辑器核对此次的空白练习文件。",
        '切换英文输入。输入第一行 marker = "MENTOR-OK"，它把待计数文本存入变量 marker。',
        "按 Enter 换行，输入 print(len(marker))。len 会把连字符也计入，print 会显示结果。",
        "按 Ctrl+S 保存。",
        "按 Ctrl+Shift+P，打开命令面板。",
        "搜索 Terminal: Create New Terminal，选择「终端: 创建新的终端」。首次使用终端时，核对打开的是本轮练习文件，再决定是否信任。",
        '在集成终端输入 py -3 "{sample}" 并回车，核对输出是否为 9。',
    ),
    "vscode": (
        "VSCODE_ROOT", "Microsoft VS Code", "Code.exe", "mentor-length.py",
        "在编辑区按 Ctrl+Home，把光标移到第 1 行开头。",
        "按 Ctrl+F，打开当前文件的查找框。",
        "在查找框输入 marker，核对 1 of 2。第 1 行高亮的位置为变量赋值。",
        "在查找框按一次 Enter，核对 2 of 2。第 2 行高亮的位置是 len(marker) 的实参。",
    ),
    "ida": (
        "IDA_ROOT", "IDA Professional 9.4", "ida.exe", "mentor-pixels.pe",
        "在 Load a new file 窗口核对首选格式 Portable executable for AMD64 (PE)。",
        "点击 OK，在 IDA View 中等待初步分析完成。",
        "在反汇编视图按 G，打开 Jump!。",
        "输入 pixel_count，核对结果中的函数名。",
        "按 Enter 跳到 pixel_count。",
        "按 F5 打开 Pseudocode，读出 return 512，对照原 C 函数计算的 32 × 16。",
    ),
    "x64dbg": (
        "X64DBG_ROOT", "x64dbg", "release/x64/x64dbg.exe", "mentor-pixels.pe",
        "先看窗口标题，核对正在调试的是 mentor-pixels.exe。在 CPU 页确认当前模块。",
        "本次从 ntdll 的系统断点按一次 F9，到达 mentor-pixels.exe 的入口。若当前已在样本入口，直接核对指令。",
        "从 RIP 所指行读 mov eax,200，下一行是 ret。x64dbg 此处按十六进制显示立即数。",
        "仅在 RIP 指向这条 mov 指令时按一次 F7。核对 RIP 移到 ret，RAX 为 0000000000000200，即十进制 512。",
    ),
    "yakit": (
        "YAKIT_ROOT", "one_fox/tools/gui_other/yakit/Yakit", "Yakit.exe", "mentor-codec.txt",
        "在本地模式的项目管理页选择「临时项目」。",
        "在窗口顶部 Codec 左侧输入框键入 MENTOR-OK，共 9 个 ASCII 字符。",
        "在「编码」菜单选择「Base64 编码」，核对右栏 TUVOVE9SLU9L。",
        "点击两栏中间的交换箭头，确认 TUVOVE9SLU9L 已在左侧。",
        "在「解码」菜单选择「Base64 解码」，核对右栏 MENTOR-OK。",
        "点击交换箭头，让 MENTOR-OK 回到左侧。",
        "在「编码」菜单选择「十六进制编码」，核对右栏 4d454e544f522d4f4b。",
        "点击交换箭头，将这 18 个十六进制字符送到左侧。",
        "在「解码」菜单选择「十六进制解码」，核对右栏再次显示 MENTOR-OK。",
    ),
    "finalshell-help": (
        "FINALSHELL_ROOT", "finalshell", "finalshell.exe", "mentor-finalshell-shortcuts.txt",
        "点击 FinalShell 主窗口右上角的三横线菜单。",
        "将指针移到「帮助」，查看弹出的子菜单。",
        "点击「终端使用帮助」，核对新窗口的标题。",
        "读「终端」一栏。Alt 用于打开命令历史，Ctrl 切换到命令输入框。",
        "读「命令输入框」一栏。Tab 用于补全，Ctrl 切换回终端。",
        "读「列表窗口」一栏。用上下箭头选择行，Alt、Tab 或 Esc 可关闭窗口。",
    ),
}


def find_program(env_name, package, relative):
    roots = []
    if os.environ.get(env_name):
        roots.append(Path(os.environ[env_name]))
    for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(name):
            roots.append(Path(os.environ[name]) / package)
    roots.append(Path("D:/Program Files") / package)
    if env_name == "JADX_ROOT":
        roots.append(Path("D:/MCP/jadx-mcp") / package)
    if env_name == "TRAE_ROOT":
        roots.append(Path("D:/Programs") / package)
    if env_name == "IDA_ROOT":
        roots.append(Path("D:/IDA94"))
    if env_name == "X64DBG_ROOT":
        roots.append(Path("D:/x64dbg"))
    if env_name in ("TRAE_ROOT", "VSCODE_ROOT") and os.environ.get("LOCALAPPDATA"):
        roots.append(Path(os.environ["LOCALAPPDATA"]) / "Programs" / package)
    if env_name == "VSCODE_ROOT":
        repo = Path(__file__).resolve().parents[2]
        roots.append(repo.parent.parent / "work" / "editor-test-runtime" / "app")
    for root in roots:
        program = root / relative
        if program.is_absolute() and program.is_file():
            return program
    raise FileNotFoundError(f"未找到 {Path(relative).name}。请将 {env_name} 设为 {package} 的安装目录。")


def practice(tool):
    env_name, package, relative, filename, *checks = LESSONS[tool]
    program = find_program(env_name, package, relative)
    sample = (FILES / filename).resolve(strict=True)
    arguments = [str(sample)]
    working_directory = program.parent
    if tool in ("ctf-neta", "lovelyspark", "finalshell-help"):
        arguments = []
    elif tool == "yakit":
        profile = Path(tempfile.gettempdir()) / "ctf-mentor-yakit-profile"
        arguments = ["--user-data-dir", str(profile)]
    elif tool in ("ida", "x64dbg"):
        payload = sample.read_bytes()
        if hashlib.sha256(payload).hexdigest() != "da7dd1951d8cea6bd96fe8d100562c5125bf333ea0da8676c5ef48c7928e79e9":
            raise ValueError("mentor-pixels.pe 的 SHA-256 与项目练习样本不符。请恢复项目中的原文件。")
        working_directory = Path(tempfile.mkdtemp(prefix=f"ctf-mentor-{tool}-"))
        sample = working_directory / "mentor-pixels.exe"
        sample.write_bytes(payload)
        arguments = [str(sample)]
        if tool == "ida":
            arguments.insert(0, f"-o{working_directory / 'mentor-pixels-training.i64'}")
    elif tool in ("trae", "vscode"):
        if tool == "trae":
            practice_dir = Path(tempfile.mkdtemp(prefix="ctf-mentor-trae-"))
            sample = practice_dir / filename
            sample.touch()
        profile = Path(tempfile.gettempdir()) / "ctf-mentor-editor-profiles" / tool
        arguments = ["--user-data-dir", str(profile), "--extensions-dir", str(profile / "extensions"),
                     "--disable-extensions", "--new-window", "--goto", f"{sample}:1:1"]
        working_directory = sample.parent
    elif tool == "peid":
        arguments = [sample.name]
        working_directory = sample.parent
    elif tool == "winmerge":
        revised = (FILES / "mentor-revised.txt").resolve(strict=True)
        arguments = ["/u", "/wl", "/wr", str(sample), str(revised)]
    elif tool == "stegsolve":
        arguments = ["-jar", str(program)]
        java_home = os.environ.get("JAVA_HOME")
        javaw = Path(java_home) / "bin/javaw.exe" if java_home else None
        if not javaw or not javaw.is_file():
            javaw = shutil.which("javaw.exe")
        if not javaw:
            raise FileNotFoundError("请将 JAVA_HOME 设为本机 Java 目录，或将 javaw.exe 加入 PATH。")
        program = Path(javaw)
    elif tool == "wireshark":
        arguments = ["-r", str(sample), "-Y", "udp.dstport == 4242", "-g", "1"]
    elif tool == "010-width":
        arguments = [str(sample), "-readonly", "-select:16:4"]
    elif tool == "jadx":
        gui_jar = (program.parents[2] / "lib" / "jadx-gui-1.5.6-all.jar").resolve(strict=True)
        arguments = ["-cp", str(gui_jar), "jadx.gui.JadxGUI", "--select-class", "practice.Marker", str(sample)]

    name = "JADX GUI" if tool == "jadx" else program.name
    if tool == "ctf-neta":
        input("第 1 步　按 Enter 打开 CTF-NetA 启动器。")
    elif tool == "lovelyspark":
        input("第 1 步　按 Enter 打开 LovelySpark。")
    elif tool == "winmerge":
        input("第 1 步　按 Enter 用 WinMerge 以只读方式对照 mentor.txt 和 mentor-revised.txt。")
    elif tool == "stegsolve":
        input("第 1 步　按 Enter 打开 StegSolve。")
    elif tool == "trae":
        input(f"第 1 步　按 Enter 在 TRAE CN 的独立练习窗口打开空白文件 {sample}。")
    elif tool == "yakit":
        input("第 1 步　按 Enter 打开 Yakit 练习窗口。")
    elif tool == "finalshell-help":
        input(f"第 1 步　练习题卡位于 {sample}。按 Enter 启动 FinalShell。")
    elif tool in ("ida", "x64dbg"):
        input(f"第 1 步　按 Enter 用 {name} 打开项目数学练习的临时副本 {sample}。")
    else:
        input(f"第 1 步　按 Enter 用 {name} 打开练习文件 {filename}。")
    subprocess.Popen([str(program), *arguments], cwd=working_directory)
    for number, check in enumerate(checks, start=2):
        print(f"第 {number} 步　{check.format(sample=sample)}")
        input("请在工具窗口核对并记下实际读数，回到这里按 Enter 继续。")
    print("练习结束。可将刚记录的读数和对应的窗口截图一起交给导师。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=LESSONS)
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "请在安装相应工具的 Windows 电脑上运行。\n")
    try:
        practice(args.tool)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    except (EOFError, KeyboardInterrupt):
        parser.exit(0, "\n本次练习已结束。\n")
