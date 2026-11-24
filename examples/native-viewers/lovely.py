"""在 LovelymemLuxe 的离线答题板逐项阅读本地练习。"""
import argparse
import os
from pathlib import Path
import subprocess


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path,
                        default=Path("D:/Program Files/Lovelymem_1113/LovelymemLuxe/LovelymemLuxe.exe"),
                        help="LovelymemLuxe.exe 的完整路径。")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "此入口使用 Windows 的 LovelymemLuxe.exe。\n")
    try:
        exe = args.program.resolve(strict=True)
        template = (Path(__file__).resolve().parents[2] / "web/practice/files/mentor-answerboard.json").resolve(strict=True)
        input("按 Enter 启动 LovelymemLuxe。")
        subprocess.Popen([str(exe)], cwd=exe.parent)
        print("选择“不加载内存直接进入”，再点左栏“更多工具”中的“答题板”。")
        input("找到左上方的文件夹图标“打开”后，回到终端按 Enter。")
        print("点“打开”，在文件名框中输入以下路径，然后确认。")
        print(template)
        input("看第一格，读出 UDP 目的端口，再按 Enter。")
        print("第一格写的是 4242。第二格给出了三个十六进制字节，对照 ASCII 表逐个读。")
        input("读出第二格的三个字符后按 Enter。")
        print("4D、45、4E 依次对应 M、E、N。")
    except OSError as error:
        parser.exit(1, f"{error}\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "\n回放结束。\n")
