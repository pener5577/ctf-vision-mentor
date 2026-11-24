"""在 Sonic Visualiser 图形界面里比较项目 WAV 的波形和频谱图。"""
import argparse
import os
from pathlib import Path
import subprocess


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    suite = Path(os.environ.get("CTFTOOLS_ROOT", "D:/Program Files/CTFtools_all"))
    default = suite / "7z.dist/libdll/misc/SonicVisualiser/SonicVisualiser.exe"
    parser.add_argument("--program", type=Path, default=default, help="SonicVisualiser.exe 的完整路径。")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "此入口使用 Windows 的 SonicVisualiser.exe。\n")
    try:
        exe = args.program.resolve(strict=True)
        wave = (Path(__file__).resolve().parents[2] / "web/practice/files/mentor-tone.wav").resolve(strict=True)
        print("目的　打开一秒的固定 WAV，检查整段录音何时有声。")
        input("按 Enter 在 Sonic Visualiser 打开文件。")
        subprocess.Popen([str(exe), "--no-audio", "--no-osc", str(wave)], cwd=exe.parent)
        print("按 F 将整个文件放入视图。在状态栏确认 0.000 到 1.000 秒，找出中间有声的起止点。")
        input("读出这两个时间以后，回到终端按 Enter。")
        print("按 G 添加频谱图。在下窗找到橙色横线，对照上窗中的有声区间。")
        input("核对时间和频率后按 Enter。")
        print("读数　约 0.25 到 0.75 秒有声。下窗约 1 kHz 处的亮线在这段时间保持水平。")
    except OSError as error:
        parser.exit(1, f"{error}\n")
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "\n回放结束。\n")
