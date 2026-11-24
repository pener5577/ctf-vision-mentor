"""用 Exeinfo PE 查看项目自制样本的入口和 PE 头。"""
import argparse
import os
from pathlib import Path
import subprocess


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path,
                        default=Path("D:/CTF-OS-Tools/ExeinfoPE-1.0.0/ExeinfoPE/exeinfope.exe"),
                        help="exeinfope.exe 的完整路径。")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "此入口使用 Windows 的 exeinfope.exe。\n")
    try:
        exe = args.program.resolve(strict=True)
        fixture = (Path(__file__).resolve().parents[2] / "web/practice/files/mentor-pixels.pe").resolve(strict=True)
        input("按 Enter 用 Exeinfo PE 打开项目的像素计数样本。")
        subprocess.Popen([str(exe), str(fixture)], cwd=exe.parent)
        print("在主窗读 Entry Point、File Offset 和 EP Section，分别记录入口 RVA、文件偏移和所属节。")
        input("记下三个值后按 Enter。")
        print("入口 RVA 为 0x1000，文件偏移为 0x400，所属节为 .text。")
        print("点主窗右侧的 PE，打开 Header info。在 From header 列读 Magic optional header 和 Image Base，再看 Machine type。")
        input("读出这三个字段后按 Enter。")
        print("020B 表示 PE32+；Image Base 是 0x140000000，Machine type 是 0x8664 AMD x64。")
    except OSError as error:
        parser.exit(1, f"{error}\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "\n回放结束。\n")
