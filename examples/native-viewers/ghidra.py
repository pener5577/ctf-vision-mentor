"""在 Kali 的 Ghidra CodeBrowser 里核对固定样本的入口返回值。"""
import argparse
import os
from pathlib import Path
import subprocess


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distro", default="kali-linux", help="Windows 下安装 Ghidra 的 WSL 发行版名称。")
    parser.add_argument("--program", default="/usr/bin/ghidra", help="Linux 中的 Ghidra 启动程序。")
    args = parser.parse_args()
    prefix = ["wsl.exe", "-d", args.distro, "--exec"] if os.name == "nt" else []
    try:
        sample = str((Path(__file__).resolve().parents[2] / "web/practice/files/mentor-pixels.pe").resolve(strict=True))
        if prefix:
            sample = subprocess.check_output([*prefix, "wslpath", "-u", sample],
                                             encoding="utf-8").strip()
        input("按 Enter 准备临时 Ghidra 工程目录并打开图形界面。")
        project = subprocess.check_output([*prefix, "mktemp", "-d", "-t", "ghidra-mentor-XXXXXXXX"],
                                          encoding="utf-8").strip()
        subprocess.Popen([*prefix, args.program])
        print("在项目管理器选 File → New Project，使用 Non-Shared Project。")
        print(f"工程目录填 {project}，工程名填 PixelPractice，再点击 Finish。")
        input("看到 PixelPractice 后按 Enter。")
        print(f"选 File → Import File（I），在文件名框输入 {sample}")
        input("读出 Format、Language，再确认导入，回到终端按 Enter。")
        print("本样本显示 Portable Executable (PE) 和 x86:LE:64:default:windows。")
        print("双击工程中的 mentor-pixels.pe，收到分析提示时点 Yes，再用默认选项点 Analyze。")
        input("CodeBrowser 完成分析后按 Enter。")
        print("在 Listing 内按 G，输入 140001000 并确认。读这一地址的指令和下一条指令。")
        input("记下两条指令后按 Enter。")
        print("依次是 MOV EAX,0x200 和 RET。点 MOV 行，在右侧 Decompiler 读 entry 的返回值。")
        input("读出返回值后按 Enter。")
        print("反编译器显示 return 0x200;，换算为十进制是 512。")
    except (OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "\n回放结束。\n")
