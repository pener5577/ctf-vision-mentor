# 原生查看器练习

在 Windows 打开项目根目录，从下面选一个回放。终端每次显示当前操作和目的，按 Enter 后打开样本。切到工具窗口完成这一步并读出结果，再回到终端继续。

本机 WinHex 回放使用 X-Ways 签名的 21.9 便携版。其他机器可用 `--program` 传入该机器的 `winhex.exe` 完整路径。[厂商便携运行说明](https://www.x-ways.net/winhex/setup.html)

| 命令 | 屏幕上可以核对什么 |
| --- | --- |
| `py examples/native-viewers/replay.py winhex` | 在 WinHex 21.9 打开 [mentor.txt](../../web/practice/files/mentor.txt)，从文件信息读出 43 字节，在 Offset 为 `00000020` 的行读出 `MENTOR-OK`。 |
| `py examples/native-viewers/replay.py honeyview` | 在 [PNG 棋盘](../../web/practice/files/mentor-checker.png) 中数出八列四行。按 Tab 显示文件信息，可读出 477B、256 × 128 和 RGB24。 |
| `py examples/native-viewers/replay.py jd-gui` | 打开[练习 JAR](../../web/practice/files/mentor-bytecode.jar)，点开 `practice` 包，再双击 `Marker.class`。右侧 `label()` 的返回值是 `"MENTOR-OK"`。 |
| `py examples/native-viewers/replay.py vscode` | 先在 VS Code 单文件视图读 `mentor.txt` 第 2 行，再用内置比较编辑器读两侧的 `MENTOR-OK` 和 `MENTOR-GO`。网页上的[比较附件](../../web/practice/files/mentor-comparison.zip)包含两份文本，回放直接使用项目中的同名文件。 |

JD-GUI 在本机使用 1.6.6 的应用 JAR 和 Java 8。其他安装位置可以传 `--program "JD-GUI 的 JAR 完整路径"` 和 `--java "javaw.exe 的完整路径"`。Honeyview 与 VS Code 也可用 `--program` 指定可执行文件。设置了 `CTFTOOLS_ROOT` 的机器会从该目录查找 Honeyview 和工具包内的 Java。

VS Code 会在系统临时目录的 `ctf-vision-mentor-code-views` 中保存独立的练习配置，使第二步在同一练习窗口打开比较。首次打开时如果出现欢迎页，点击 `mentor.txt` 标签即可。配套截图显示实际窗口读数，编辑器截图只保留文本区域。

## MMSSTV 接收本地棋盘


运行 `py examples/native-viewers/mmsstv.py`。如果 MMSSTV 安装在其他目录，可以用 `--program` 指定程序的完整路径。

在 MMSSTV 切到 **RX**，从 **File → Play sound from the file** 打开[练习声音文件](../../web/practice/files/mentor-bw8.mmv)。窗口前方出现 **Adjust Play position** 时，可以点 **Hide** 继续观察 RX。文件约 10.54 秒，接收模式显示 **B/W 8**，棋盘从上往下还原。完整画面是四列三行，第一行以白格开始。可对照[部分接收](../../web/practice/evidence/direct-mmsstv-receiving.png)和[完整棋盘](../../web/practice/evidence/direct-mmsstv-checker.png)。

本项目的 MMV 是按 B/W 8 模式合成的黑白图案，采样率 11025 Hz。接收流程只读取本地文件。格式可查 MMSSTV 作者发布的[声音文件实现](https://github.com/n5ac/mmsstv/blob/master/Sound.cpp)和[模式时序](https://github.com/n5ac/mmsstv/blob/master/sstv.cpp)。

## Sonic Visualiser 波形与频谱图

运行 `py examples/native-viewers/sonic.py`。打开同一个[音频样本](../../web/practice/files/mentor-tone.wav)后，按 **F** 调整显示比例，按 **G** 添加频谱图。可对照[波形](../../web/practice/evidence/direct-sonic-waveform.png)中的 0.25–0.75 秒和[频谱图](../../web/practice/evidence/direct-sonic-spectrogram.png)中约 1 kHz 的水平亮线。

本机实测使用工具包中的 Windows 版 5.0.1，在 WSL/Wine 的临时实例中运行。该实例只有回环接口，没有外网路由。Windows 上第一次启动时，应用会单独询问联网偏好，并按版本保存到当前用户的配置。回放传入的 `--no-audio` 和 `--no-osc` 分别关闭音频设备和 OSC 端口。其他位置可用 `--program` 指定可执行文件。[Sonic Visualiser 官方操作说明](https://www.sonicvisualiser.org/doc/reference/5.0.1/en/)

## LovelymemLuxe 离线答题板

运行 `py examples/native-viewers/lovely.py`。在 LovelymemLuxe 2.5.0 选择“不加载内存直接进入”，依次点击“更多工具”与“答题板”，再用[文件夹图标](../../web/practice/evidence/direct-lovely-board-open.png)打开[两题练习模板](../../web/practice/files/mentor-answerboard.json)。第一格能读到 [UDP 目的端口 4242](../../web/practice/evidence/direct-lovely-board-port.png)。第二格列出 [4D 45 4E](../../web/practice/evidence/direct-lovely-board-ascii.png)，按 ASCII 表依次对应 M、E、N。

模板的两个代码格都是空的。两张题干截图分别裁自原窗口的端口与十六进制字节区域。其他安装位置可用 `--program` 指定。

## Exeinfo PE 静态读取入口与架构

运行 `py examples/native-viewers/exeinfo.py`。打开[自制的像素计数 PE](../../web/practice/files/mentor-pixels.pe)，在[主窗](../../web/practice/evidence/direct-exeinfo-entry.png)读入口 RVA `0x1000`、文件偏移 `0x400` 和节名 `.text`。接着点右侧 **PE**，在[头信息页](../../web/practice/evidence/direct-exeinfo-header.png)的 **From header** 列读到 Magic `020B`（PE32+）和 Image Base `140000000`，下方 **Machine type** 显示 `0x8664 AMD x64`。其他安装位置可用 `--program` 指定。

## Ghidra CodeBrowser 静态读取返回值

运行 `py examples/native-viewers/ghidra.py`。本机实测使用 Kali 的 Ghidra 12.1.1 图形界面。回放输出新建工程的临时目录和[练习样本](../../web/practice/files/mentor-pixels.pe)的 Linux 路径。在 Windows 可用 `--distro` 指定已安装 Ghidra 的 WSL 发行版，在 Kali 中也可直接使用 `python3` 运行同一入口。

1. 新建 **Non-Shared Project**，从 **File → Import File** 选取样本，观察[格式和语言](../../web/practice/evidence/direct-ghidra-import.png)。
2. 双击[工程树中的样本](../../web/practice/evidence/direct-ghidra-project.png)，选择 **Yes → Analyze**。本机完成分析后提示未找到合适的 PDB，点 **OK** 即可继续读入口。
3. 在 **Listing** 按 **G**，输入[入口地址 140001000](../../web/practice/evidence/direct-ghidra-goto.png)。该地址等于映像基址 `0x140000000` 加入口 RVA `0x1000`。
4. 在[指令列表](../../web/practice/evidence/direct-ghidra-listing.png)读到 `MOV EAX,0x200` 和 `RET`，点击第一条指令。在[反编译窗口](../../web/practice/evidence/direct-ghidra-decompile.png)读到 `return 0x200;`，也就是 512。
