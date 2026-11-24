"""在 CTF-OS 清单对应的 Windows 工具中逐步核对练习数据。"""

import argparse
import json
import os
from pathlib import Path
import subprocess


PRACTICE = Path(__file__).resolve().parents[2] / "web" / "practice"
PROGRAMS = {
    "aes": ("CTF AES", "CTF-AES/CTF_AES加解密工具.exe"),
    "sm4": ("国密 SM4", "SM4/国密SM4加解密工具.exe"),
}


def replay(tool, root):
    label, relative = PROGRAMS[tool]
    program = (root / relative).resolve(strict=True)
    records = json.loads((PRACTICE / "verified.json").read_text(encoding="utf-8-sig"))
    fixture = "files/mentor-block-ciphers.json"
    lesson = next((row for row in records if row["tool"] == label and row.get("fixture") == fixture), None)
    if lesson is None:
        raise ValueError(f"练习目录中缺少 {label} 的固定样本记录。")

    for number, step in enumerate(lesson["steps"], start=1):
        print(f"第 {number} 步　{step['purpose']}\n{step['action']}")
        if number == 1:
            input("按 Enter 启动工具。")
            subprocess.Popen([str(program)], cwd=program.parent)
        print(f"核对　{step['observed']}")
        print(f"截图　{PRACTICE / step['evidence']}")
        input("请在窗口完成本步，回到这里按 Enter 继续。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=PROGRAMS)
    parser.add_argument("--root", type=Path, default=Path(os.environ.get("CTF_OS_NATIVE_ROOT", "D:/CTF-OS-Tools/From-CTF-OS")),
                        help="含 CTF-AES 和 SM4 子目录的本地工具根目录")
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "此练习需要 Windows 版桌面工具。\n")
    try:
        replay(args.tool, args.root)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    except (EOFError, KeyboardInterrupt):
        parser.exit(0, "\n已结束本次练习。\n")
