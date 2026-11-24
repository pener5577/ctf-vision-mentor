"""在 WSL 的可见终端中逐步运行本地样本练习。"""

import argparse
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


SAMPLES = Path(__file__).resolve().parents[2] / "web" / "practice" / "files"
LESSONS = {
    "file": (
        ("先从文件内容判断图像的格式和尺寸。",
         ["file", "-b", "mentor.png"]),
        ("查看同一文件的 MIME 类型。",
         ["file", "-b", "--mime-type", "mentor.png"]),
    ),
    "strings": (
        ("列出长度至少为八的连续可打印字符。",
         ["strings", "-n", "8", "mentor.txt"]),
        ("以十六进制显示每段文字的起始偏移。",
         ["strings", "-t", "x", "mentor.txt"]),
    ),
    "xxd": (
        ("按单字节查看文件头和 IHDR 标记。",
         ["xxd", "-g", "1", "-l", "32", "mentor.png"]),
        ("从偏移 16 起读取两个四字节大端数。",
         ["xxd", "-g", "4", "-s", "16", "-l", "8", "mentor.png"]),
    ),
    "exiftool": (
        ("查看文件格式与 MIME 类型。",
         ["exiftool", "-s", "-FileType", "-MIMEType", "mentor.png"]),
        ("只读取宽度、高度和颜色类型。",
         ["exiftool", "-s", "-ImageWidth", "-ImageHeight", "-ColorType", "mentor.png"]),
    ),
    "ffprobe": (
        ("读取容器格式和时长。",
         ["ffprobe", "-v", "error", "-show_entries", "format=format_name,duration", "-of", "default=noprint_wrappers=1", "mentor-tone.wav"]),
        ("查看音频流的编码、采样率和声道数。",
         ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels", "-of", "default=noprint_wrappers=1", "mentor-tone.wav"]),
    ),
    "openssl": (
        ("对原始文本计算 SHA-256。",
         ["openssl", "dgst", "-sha256", "mentor.txt"]),
        ("对只改了两个字母的文本重复计算。",
         ["openssl", "dgst", "-sha256", "mentor-revised.txt"]),
    ),
    "tshark": (
        ("从每个数据包读取源、目的和 UDP 长度。",
         ["tshark", "-n", "-r", "mentor.pcap", "-T", "fields", "-e", "ip.src", "-e", "udp.srcport", "-e", "ip.dst", "-e", "udp.dstport", "-e", "udp.length"]),
        ("单独读取这一包的 UDP 载荷。",
         ["tshark", "-n", "-r", "mentor.pcap", "-T", "fields", "-e", "udp.payload"]),
    ),
    "unzip": (
        ("列出归档内部的文件与大小。",
         ["unzip", "-l", "mentor.zip"]),
        ("把该条目的内容显示到终端。",
         ["unzip", "-p", "mentor.zip", "mentor.txt"]),
    ),
    "identify": (
        ("显示图像的编码格式、尺寸和位深。",
         ["identify", "-format", "%m %w x %h %z-bit\\n", "mentor.png"]),
        ("读取这张图的颜色空间。",
         ["identify", "-format", "%[colorspace]\\n", "mentor.png"]),
    ),
    "binwalk": (
        ("扫描这个小文件的格式签名，先读第一条。",
         ["binwalk", "mentor.png"]),
        ("在相同样本中只显示 zlib 识别行。",
         ["binwalk", "-y", "zlib", "mentor.png"]),
    ),
    "ffmpeg": (
        ("运行静音检测，核对首尾区间。",
         ["ffmpeg", "-hide_banner", "-nostats", "-i", "mentor-tone.wav", "-af", "silencedetect=noise=-40dB:d=0.1", "-f", "null", "-"]),
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=LESSONS)
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.exit(2, "请在已安装对应工具的 WSL 或 Linux 终端中运行。\n")
    for step, (purpose, command) in enumerate(LESSONS[args.tool], start=1):
        if not shutil.which(command[0]):
            parser.exit(1, f"此终端找不到 {command[0]}。\n")
        print(f"\n第 {step} 步  {purpose}")
        print("$ " + shlex.join(command))
        input("按 Enter 运行这一步 > ")
        result = subprocess.run(command, cwd=SAMPLES)
        if result.returncode:
            parser.exit(result.returncode, f"{command[0]} 退出码为 {result.returncode}。\n")
    input("\n核对终端读数后，按 Enter 结束。")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n已结束练习。")
