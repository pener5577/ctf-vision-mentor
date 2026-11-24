"""打开 Windows 计算器或 Qalculate，用练习 PNG 的尺寸逐步换算。"""
import argparse
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=("windows", "gtk", "qt"))
    parser.add_argument("--program", type=Path, help="指定该前端的可执行程序。")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(2, "请在 Windows 中运行。\n")
    suite = Path(os.environ.get("CTFTOOLS_ROOT", "D:/Program Files/CTFtools_all"))
    if args.tool == "windows":
        exe = args.program or Path(os.environ["SystemRoot"]) / "System32/calc.exe"
        values = []
        steps = ("打开导航，选「程序员」，点 HEX，输入 20。核对 DEC 32、OCT 40 和 BIN 0010 0000。",
               "点 DEC，再按乘号、1、6、等号。核对十进制 512 和十六进制 200。")
    else:
        exe = args.program or suite / "7z.dist/libdll/qalculate" / f"qalculate-{args.tool}.exe"
        values = ["32 * 16"]
        steps = ("查看输入区的 32 × 16，确认结果 512。",)
        if args.tool == "gtk":
            steps += ("将输入替换为 32 * 16 * 3，按 Enter。核对八位 RGB 像素共需 1536 字节。",)
        else:
            steps += ("将输入替换为 512 / 8，点击等号。核对一位位平面需要 64 字节。",)
    exe = exe.resolve(strict=True)
    input("按 Enter 打开计算器。")
    subprocess.Popen([str(exe), *values], cwd=exe.parent)
    for step in steps:
        print(step)
        input("请在窗口中核对，再按 Enter 继续。")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n练习结束。")
