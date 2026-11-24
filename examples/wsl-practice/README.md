# WSL 可见终端练习

在项目根目录打开 Kali WSL 终端。先选一个工具，例如：

```bash
python3 examples/wsl-practice/replay.py xxd
```

如果已在 Windows PowerShell 中打开项目根目录，也可以直接运行：

```powershell
wsl -d kali-linux --exec python3 examples/wsl-practice/replay.py xxd
```

每步先显示目的和即将运行的命令。按一次 Enter 后，终端运行该命令并保留实际输出。可以在窗口中截图，把命令和对应读数一并放进 WP。回放使用项目自带的[练习文件](../../web/practice/files/)和当前发行版里的程序。

| 工具参数 | 窗口中要核对的内容 |
| --- | --- |
| `file` | 识别 PNG 的格式、尺寸与 MIME 类型 |
| `strings` | 从文本的可打印片段定位标记 |
| `xxd` | 从 PNG 的字节读取宽和高 |
| `exiftool` | 通过元数据核对 PNG 的格式与尺寸 |
| `ffprobe` | 区分 WAV 容器与其中的音频流 |
| `openssl` | 用 SHA-256 对照两份文本 |
| `tshark` | 在离线抓包中读 UDP 端点与载荷 |
| `unzip` | 核对 ZIP 目录并读取条目内容 |
| `identify` | 查看 PNG 的几何信息和颜色空间 |
| `binwalk` | 定位 PNG 及内部 zlib 数据的文件偏移 |
| `ffmpeg` | 从生成的正弦波样本中找出两段静音 |
| `wsl` | 在 Kali 终端确认 WSL 2 并读取 Windows 上的样本 |
| `z3` | 验证宽度约束的唯一整数解 |
| `git` | 对比两份文本在 Git 中的对象标识 |
| `python` | 逐步从 PNG 字节读取签名与尺寸 |
| `gcc` | 观察 C 预处理器展开常量宏 |
| `gdb` | 在练习目标文件的调试信息中阅读函数源码 |
| `gdb-multiarch` | 在自己的 ARM64 目标文件中查看返回常量的函数 |
| `gcc-arm64` | 核对 aarch64-linux-gnu 编译目标与对象文件 |
| `gcc-armhf` | 核对 arm-linux-gnueabihf 编译目标与对象文件 |
| `gcc-arm` | 核对 arm-linux-gnueabi 编译目标与对象文件 |
| `gcc-mips` | 核对 MIPS 编译目标与函数的汇编输出 |
| `qemu-x64` | 用 qemu-x86_64 运行项目自带的问候程序 |
| `qemu-arm64` | 用 qemu-aarch64 运行项目自带的问候程序 |
| `qemu-arm` | 用 qemu-arm 运行项目自带的问候程序 |
| `qemu-mips` | 用 qemu-mips 运行项目自带的问候程序 |
| `qemu-mipsel` | 用 qemu-mipsel 运行项目自带的问候程序 |
| `vim`、`nvim` | 在编辑器中逐键查找第 2 行的 `MENTOR-OK`，查看 `fileformat=dos`。 |
| `capinfos` | 读取以太网抓包的格式、帧数和两种长度 |
| `editcap` | 将离线抓包的指定帧另存为 pcapng |
| `mergecap` | 合并两份单帧练习抓包并核对帧数 |
| `7z` | 在终端查看 ZIP 条目并测试归档完整性 |
| `readelf` | 从自制 ELF 目标文件核对函数符号 |
| `objdump` | 阅读自制函数的常量返回指令 |
| `radare2` | 从自制 ELF 中定位像素常量函数 |
| `foremost` | 从离线图像样本中恢复 PNG 并对比字节 |
| `mmls` | 找出 FAT12 的起始扇区、扇区数和容量 |
| `fls` | 在该分区列出 NOTE.TXT，读取其编号、日期和字节数 |
| `icat` | 用文件编号 3 从同一分区读取 NOTE.TXT 的正文 |
| `tcpdump` | 从固定抓包读取 UDP 端口，再从 ASCII 视图找出载荷 |
| `sqlite` | 查看表结构，按端口 4242 筛出文本记录 |
| `zbar` | 识别二维码，比较带码制前缀与原始文本的输出 |
| `patchelf` | 读取自制 ELF 的解释器路径和依赖库 |
| `apktool` | 解开自制的 Android 资源包，从 strings.xml 读出应用标签 |
| `pip3` | 预览并在临时目录离线安装自制 wheel，然后核对包名与版本 |
| `display` | 在 Windows 桌面打开 WSLg 的 ImageMagick 图像窗口，用空格从蓝橙棋盘翻到二维码 |

图像翻页使用 [mentor-checker.png](../../web/practice/files/mentor-checker.png) 和 [mentor-qr.png](../../web/practice/files/mentor-qr.png)。在 Windows 上运行这项练习需要可用的 WSLg 图形桌面。

OpenSSL 练习使用 `mentor-comparison.zip` 中的两份文本。项目目录内已包含这两个文件，直接运行即可。TShark 练习读取本地的单包样本 `mentor.pcap`。

GDB、交叉编译和 QEMU 练习在临时目录中构建自己的样本。QEMU 的 x86-64 练习使用 GCC，其余四个架构使用 Zig 的 C 编译器和随附运行库。可在对应的回放中看到实际目标架构和编译命令。
