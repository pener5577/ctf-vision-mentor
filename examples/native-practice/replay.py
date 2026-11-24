"""在本机 Windows 应用中逐步核对项目自带的样本。"""

import argparse
import os
from pathlib import Path
import subprocess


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
    if tool == "ctf-neta":
        arguments = []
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
    else:
        input(f"第 1 步　按 Enter 用 {name} 打开练习文件 {filename}。")
    subprocess.Popen([str(program), *arguments], cwd=program.parent)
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
    except OSError as error:
        parser.exit(1, f"{error}\n")
    except (EOFError, KeyboardInterrupt):
        parser.exit(0, "\n本次练习已结束。\n")
