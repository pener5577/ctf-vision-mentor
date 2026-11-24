"""在 Windows 的可见终端中逐步用自带命令检查练习文件。"""

import argparse
import os
from pathlib import Path
import subprocess


SAMPLES = Path(__file__).resolve().parents[2] / "web" / "practice" / "files"
LESSONS = {
    "powershell": (
        ("核对样本文件名和长度。",
         "Get-Item -LiteralPath mentor.png | Select-Object Name,Length", (0,)),
        ("读取前八个字节，并转换成十六进制签名。",
         "[BitConverter]::ToString([byte[]](Get-Content -LiteralPath mentor.png -Encoding Byte -TotalCount 8))", (0,)),
    ),
    "cmd": (
        ("在带行号的搜索结果中定位标记。",
         "findstr /n /c:MENTOR-OK mentor.txt", (0,)),
        ("逐行比较两份练习文本，读出不同的行。",
         "fc /n mentor.txt mentor-revised.txt", (1,)),
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=LESSONS)
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(2, "请在 Windows 终端中运行。\n")
    system = Path(os.environ["SystemRoot"]) / "System32"
    if args.tool == "powershell":
        shell = [str(system / "WindowsPowerShell/v1.0/powershell.exe"), "-NoProfile", "-Command"]
    else:
        shell = [str(system / "cmd.exe"), "/D", "/C"]
    for index, (purpose, command, expected) in enumerate(LESSONS[args.tool], 1):
        print(f"\n第 {index} 步  {purpose}")
        print(command)
        input("按 Enter 运行这一步 > ")
        result = subprocess.run([*shell, command], cwd=SAMPLES)
        if result.returncode not in expected:
            parser.exit(1, f"意外退出码 {result.returncode}。\n")
    input("\n核对终端读数后，按 Enter 结束。")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n已结束练习。")
