"""在 WSL 的可见终端中逐步运行本地样本练习。"""

import argparse
from contextlib import nullcontext
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile


SAMPLES = Path(__file__).resolve().parents[2] / "web" / "practice" / "files"
LESSONS = {
    "apktool": (
        ("解出自制 APK 的清单和资源表。",
         ["apktool", "d", "-p", "framework", "-o", "decoded", "mentor-resources.apk"]),
        ("读取字符串资源，从 app_name 找到应用标签。",
         ["cat", "decoded/res/values/strings.xml"]),
    ),
    "pip3": (
        ("离线预览本地 wheel 的安装计划。",
         ["pip3", "--isolated", "--disable-pip-version-check", "install", "--no-index", "--no-deps",
          "--target", "stage", "--dry-run", "mentor_marker-1.0-py3-none-any.whl"]),
        ("把这个固定练习包安装到临时目录。",
         ["pip3", "--isolated", "--disable-pip-version-check", "install", "--no-index", "--no-deps",
          "--no-compile", "--target", "stage", "mentor_marker-1.0-py3-none-any.whl"]),
        ("只列出临时目录内的包，检查名称与版本。",
         ["pip3", "--isolated", "--disable-pip-version-check", "list", "--path", "stage"]),
    ),
    "mmls": (
        ("从分区表读出 FAT12 的起始扇区和长度。",
         ["mmls", "mentor-fat12.img"]),
        ("加上字节大小列，检查 128 个扇区对应的容量。",
         ["mmls", "-B", "mentor-fat12.img"]),
    ),
    "fls": (
        ("从第 1 扇区打开 FAT12 目录，记下文本文件名和编号。",
         ["fls", "-o", "1", "mentor-fat12.img"]),
        ("切换到长列表，从 NOTE.TXT 一行读取大小和日期。",
         ["fls", "-o", "1", "-l", "mentor-fat12.img"]),
    ),
    "icat": (
        ("从 FAT12 根目录找到 NOTE.TXT 所用的元数据编号。",
         ["fls", "-o", "1", "mentor-fat12.img"]),
        ("在相同分区偏移，用编号读取文件的实际字节。",
         ["icat", "-o", "1", "mentor-fat12.img", "3"]),
    ),
    "tcpdump": (
        ("从离线包读取 UDP 目的端口与载荷长度。",
         ["tcpdump", "-nn", "-tt", "-r", "mentor.pcap"]),
        ("保留端口 4242 的报文，在 ASCII 视图中找出文本。",
         ["tcpdump", "-nn", "-tt", "-A", "-r", "mentor.pcap", "udp", "dst", "port", "4242"]),
    ),
    "sqlite": (
        ("先查看 frames 表的列名和数据类型。",
         ["sqlite3", "-readonly", "mentor-frames.sqlite", ".schema frames"]),
        ("按目的端口筛选，再读取匹配行的编号及载荷。",
         ["sqlite3", "-readonly", "-header", "-column", "mentor-frames.sqlite",
          "SELECT id, payload FROM frames WHERE dst_port = 4242;"]),
    ),
    "zbar": (
        ("识别图中的码制并读取文本。",
         ["zbarimg", "--nodbus", "--quiet", "mentor-qr.png"]),
        ("切到原始输出，核对扫码文本的内容。",
         ["zbarimg", "--nodbus", "--quiet", "--raw", "mentor-qr.png"]),
    ),
    "patchelf": (
        ("把项目的问候程序编译成动态链接的 ELF 样本。",
         ["gcc", "mentor-hello.c", "-o", "mentor-hello"]),
        ("从 ELF 的解释器字段读出动态加载器路径。",
         ["patchelf", "--print-interpreter", "mentor-hello"]),
        ("查看该程序声明的共享库依赖。",
         ["patchelf", "--print-needed", "mentor-hello"]),
    ),
    "capinfos": (
        ("查看抓包容器、帧数和记录的帧字节总数。",
         ["capinfos", "-t", "-c", "-d", "mentor.pcap"]),
        ("再查看链路封装和整个文件的大小。",
         ["capinfos", "-E", "-s", "mentor.pcap"]),
    ),
    "editcap": (
        ("保留样本中的第 1 帧，另存到临时抓包。",
         ["editcap", "-r", "mentor.pcap", "selected.pcapng", "1"]),
        ("确认输出的容器和帧数。",
         ["capinfos", "-t", "-c", "selected.pcapng"]),
    ),
    "mergecap": (
        ("将同一个一帧练习包作为两个输入。",
         ["mergecap", "-w", "combined.pcapng", "mentor.pcap", "mentor.pcap"]),
        ("对合并结果读帧数与帧数据总量。",
         ["capinfos", "-c", "-d", "combined.pcapng"]),
    ),
    "7z": (
        ("列出归档中的文件和原始大小。",
         ["7z", "l", "-ba", "mentor.zip"]),
        ("在不解压到磁盘的情况下测试归档。",
         ["7z", "t", "mentor.zip"]),
    ),
    "readelf": (
        ("把样本编译为可保留函数名的目标文件。",
         ["gcc", "-O1", "-c", "mentor-pixels.c", "-o", "mentor-pixels.o"]),
        ("查看 ELF 符号表并寻找 pixel_count。",
         ["readelf", "--wide", "--symbols", "mentor-pixels.o"]),
    ),
    "objdump": (
        ("将像素数函数优化编译为目标文件。",
         ["gcc", "-O1", "-c", "mentor-pixels.c", "-o", "mentor-pixels.o"]),
        ("仅阅读该函数的机器指令及立即数。",
         ["objdump", "-d", "-M", "intel", "--disassemble=pixel_count", "mentor-pixels.o"]),
    ),
    "radare2": (
        ("编译固定的 C 函数用于静态阅读。",
         ["gcc", "-O1", "-c", "mentor-pixels.c", "-o", "mentor-pixels.o"]),
        ("在只读会话内按函数名筛出对应符号。",
         ["radare2", "-q", "-c", "is~pixel_count", "mentor-pixels.o"]),
    ),
    "foremost": (
        ("在临时副本中按 PNG 文件特征恢复图像。",
         ["foremost", "-Q", "-t", "png", "-i", "mentor.png", "-o", "recovered"]),
        ("计算源样本和恢复结果的 SHA-256。",
         ["sha256sum", "mentor.png", "recovered/png/00000000.png"]),
    ),
    "wsl": (
        ("识别当前 Linux 内核的 WSL 版本。",
         ["uname", "-r"]),
        ("读取项目样本的文件名和字节数。",
         ["stat", "--printf=%n %s bytes\\n", "mentor.png"]),
    ),
    "z3": (
        ("用 SMT-LIB 求解 16 × width = 512，再排除候选解。",
         ["z3", "-smt2", "mentor-width.smt2"]),
    ),
    "git": (
        ("对原始文本计算 Git blob 标识。",
         ["git", "hash-object", "mentor.txt"]),
        ("对改动了两个字母的文本重复计算。",
         ["git", "hash-object", "mentor-revised.txt"]),
    ),
    "python": (
        ("读取文件开头八个字节，按十六进制显示。",
         ["python3", "-c", "from pathlib import Path; print(Path('mentor.png').read_bytes()[:8].hex(' '))"]),
        ("将 IHDR 中的两个四字节大端整数解包。",
         ["python3", "-c", "from pathlib import Path; from struct import unpack_from; print(unpack_from('>II', Path('mentor.png').read_bytes(), 16))"]),
    ),
    "gcc": (
        ("先看该源文件的用户头文件依赖。",
         ["gcc", "-MM", "mentor-pixels.c"]),
        ("展开两个宏，读出预处理后的返回表达式。",
         ["gcc", "-E", "-P", "mentor-pixels.c"]),
    ),
    "gdb": (
        ("编译自带的小函数并保留调试信息。",
         ["gcc", "-g", "-O0", "-c", "mentor-pixels.c", "-o", "mentor-pixels.o"]),
        ("在 GDB 中查询函数并显示对应源代码。",
         ["gdb", "-nx", "-q", "-batch", "-ex", "info functions pixel_count", "-ex", "list pixel_count", "mentor-pixels.o"]),
    ),
    "gdb-multiarch": (
        ("用 AArch64 汇编器生成带函数符号的目标文件。",
         ["aarch64-linux-gnu-as", "-o", "mentor-width.o", "mentor-width-arm64.s"]),
        ("在多架构 GDB 中识别架构并读取函数指令。",
         ["gdb-multiarch", "-nx", "-q", "-batch", "-ex", "show architecture", "-ex", "disassemble sample_width", "mentor-width.o"]),
    ),
    "gcc-mips": (
        ("核对交叉编译器的目标三元组。",
         ["mips-linux-gnu-gcc", "-dumpmachine"]),
        ("把固定的 C 函数编译成可阅读的 MIPS 汇编。",
         ["mips-linux-gnu-gcc", "-S", "-O1", "-o", "-", "mentor-pixels.c"]),
    ),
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


ARM_COMPILERS = {
    "gcc-arm64": "aarch64-linux-gnu-gcc",
    "gcc-armhf": "arm-linux-gnueabihf-gcc",
    "gcc-arm": "arm-linux-gnueabi-gcc",
}
for lesson, compiler in ARM_COMPILERS.items():
    LESSONS[lesson] = (
        ("核对交叉编译器的目标三元组。", [compiler, "-dumpmachine"]),
        ("从固定的 C 源码生成该目标的对象文件。",
         [compiler, "-c", "mentor-pixels.c", "-o", "mentor-pixels.o"]),
        ("查看生成文件的架构、位数与字节序。", ["file", "-b", "mentor-pixels.o"]),
    )

EMULATORS = {
    "qemu-x64": ("qemu-x86_64", ["gcc"]),
    "qemu-arm64": ("qemu-aarch64", ["zig", "cc", "-target", "aarch64-linux-musl"]),
    "qemu-arm": ("qemu-arm", ["zig", "cc", "-target", "arm-linux-musleabi"]),
    "qemu-mips": ("qemu-mips", ["zig", "cc", "-target", "mips-linux-musleabi"]),
    "qemu-mipsel": ("qemu-mipsel", ["zig", "cc", "-target", "mipsel-linux-musleabi"]),
}
for lesson, (emulator, compiler) in EMULATORS.items():
    LESSONS[lesson] = (
        ("为目标架构静态编译固定的本地问候程序。",
         [*compiler, "-static", "-O1", "-o", "mentor-hello", "mentor-hello.c"]),
        ("在用户态模拟器中运行该问候程序。", [emulator, "./mentor-hello"]),
    )

BUILD_SAMPLES = {
    "apktool": "mentor-resources.apk",
    "pip3": "mentor_marker-1.0-py3-none-any.whl",
    "patchelf": "mentor-hello.c",
    **dict.fromkeys(("editcap", "mergecap"), "mentor.pcap"),
    **dict.fromkeys(("readelf", "objdump", "radare2"), "mentor-pixels.c"),
    "foremost": "mentor.png",
    "gdb": "mentor-pixels.c",
    "gdb-multiarch": "mentor-width-arm64.s",
    "gcc-mips": "mentor-pixels.c",
    **dict.fromkeys(ARM_COMPILERS, "mentor-pixels.c"),
    **dict.fromkeys(EMULATORS, "mentor-hello.c"),
}

EDITORS = {"vim": "vim", "nvim": "nvim"}


def editor_practice(program):
    if not shutil.which(program):
        raise SystemExit(f"此终端找不到 {program}。")
    print("先确认屏幕中的两行文本。输入 /MENTOR-OK 并按 Enter，观察高亮标记和所在行。")
    print("再输入 :set fileformat? 并按 Enter，从底部读取换行格式。")
    print("查看完成后按 Esc，输入 :q! 并按 Enter 退出只读样本。")
    command = [program, "-u", "NONE", "-i", "NONE", "-n", "-R",
               "--cmd", "set fileformats=unix,dos",
               "+set number ruler hlsearch", "mentor.txt"]
    print("$ " + shlex.join(command))
    input("按 Enter 打开编辑器 > ")
    subprocess.run(command, cwd=SAMPLES, check=True)


def display_practice():
    if not shutil.which("display"):
        raise SystemExit("此终端找不到 ImageMagick 的 display。")
    print("第一张是四行八列的蓝橙棋盘。看到后，点击图像窗口的标题栏使它获得焦点。")
    print("按空格移到下一张。核对蓝橙方格变成黑白二维码，标题的文件名也随之改变。")
    input("按 Enter 在图形桌面打开这两张图 > ")
    subprocess.run(["display", "-title", "%f | ImageMagick Display",
                    "mentor-checker.png", "mentor-qr.png"], cwd=SAMPLES, check=True)


def run_steps(tool, directory):
    for step, (purpose, command) in enumerate(LESSONS[tool], start=1):
        if not shutil.which(command[0]):
            raise SystemExit(f"此终端找不到 {command[0]}。")
        print(f"\n第 {step} 步  {purpose}")
        print("$ " + shlex.join(command))
        input("按 Enter 运行这一步 > ")
        result = subprocess.run(command, cwd=directory)
        if result.returncode:
            raise SystemExit(f"{command[0]} 退出码为 {result.returncode}。")
    input("\n核对终端读数后，按 Enter 结束。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=sorted(set(LESSONS) | set(EDITORS) | {"display"}))
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.exit(2, "请在已安装对应工具的 WSL 或 Linux 终端中运行。\n")
    if args.tool == "display":
        display_practice()
        return
    if args.tool in EDITORS:
        editor_practice(EDITORS[args.tool])
        return
    source = BUILD_SAMPLES.get(args.tool)
    directory = tempfile.TemporaryDirectory(prefix="ctf-mentor-") if source else nullcontext(SAMPLES)
    with directory as work:
        if source:
            shutil.copyfile(SAMPLES / source, Path(work) / source)
        run_steps(args.tool, work)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n已结束练习。")
