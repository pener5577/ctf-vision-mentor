"""在 MMSSTV 接收页手动回放项目提供的本地声音文件。"""
import argparse
import os
from pathlib import Path
import subprocess


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, default=Path("D:/Ham/MMSSTV/MMSSTV.EXE"),
                        help="本机 MMSSTV.exe 的完整路径。")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "此回放需要安装 MMSSTV 的 Windows 电脑。\n")
    try:
        sample = (Path(__file__).resolve().parents[2] / "web/practice/files/mentor-bw8.mmv").resolve(strict=True)
        program = args.program.resolve(strict=True)
        print("目的　打开接收器。若 MMSSTV 已打开，可直接切到原窗口。")
        if input("Enter 打开程序，已经打开则输入 y 后回车。").strip().casefold() != "y":
            subprocess.Popen([str(program)], cwd=program.parent)
        print("在 MMSSTV 中选择 RX 标签，点 File → Play sound from the file。")
        print(f"选择本地声音文件　{sample}")
        input("在 RX 中看到图像顶端出现条纹后，回到这里按 Enter。")
        print("目的　核对接收模式与行的间隔。观察 RX Mode 的 B/W 8 和逐行延伸的黑白区域。")
        input("等棋盘接收完整后按 Enter。")
        print("结果　四列三行，左上为白。第二行与第一行黑白互换，第三行与第一行相同。")
    except OSError as error:
        parser.exit(1, f"{error}\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "\n回放结束。\n")
