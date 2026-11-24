# 原生工具逐步练习

在 Windows 的项目根目录执行下列任一命令。第一次回车后会启动对应应用。CTF-NetA 从启动器进入主程序后手动选文件，StegSolve 在 File 菜单中打开图片，LovelySpark 在主界面选择抓包文件。Yakit 使用临时项目，FinalShell 从菜单打开帮助。每一步都在终端给出要查看的位置，当前窗口的实际读数由操作者核对并记下。回到终端按 Enter 继续，Ctrl+C 可结束提示。应用窗口可留作复盘。

| 命令 | 练习 |
| --- | --- |
| `py -3 examples/native-practice/replay.py 7zip` | 用 7-Zip File Manager 打开 [mentor.zip](../../web/practice/files/mentor.zip)，读归档的条目数、文件名和原始大小。 |
| `py -3 examples/native-practice/replay.py tweakpng` | 用 TweakPNG 打开 [mentor.png](../../web/practice/files/mentor.png)，沿数据块列表找到 IHDR 并核对图像尺寸。 |
| `py -3 examples/native-practice/replay.py wireshark` | 用 Wireshark 读取 [mentor.pcap](../../web/practice/files/mentor.pcap)，初始视图按 UDP 目的端口 4242 过滤并定位第 1 帧。 |
| `py -3 examples/native-practice/replay.py rehex` | 用 ReHex 打开 [mentor.txt](../../web/practice/files/mentor.txt)，沿字符区读出 `MENTOR-OK`，再从左侧偏移定位标记的首字节。 |
| `py -3 examples/native-practice/replay.py jadx` | 用 JADX GUI 打开 [mentor-bytecode.jar](../../web/practice/files/mentor-bytecode.jar)，定位 `practice.Marker`，查看 `label()` 的返回值。 |
| `py -3 examples/native-practice/replay.py 010-width` | 用 010 Editor 只读打开 [mentor.png](../../web/practice/files/mentor.png)，从偏移 `0x10` 的四字节选区核对 PNG 的宽度，再从紧随的四字节读取高度。 |
| `py -3 examples/native-practice/replay.py ctf-neta` | 在启动器点「一键启动」，在主程序手动选取 [mentor.pcap](../../web/practice/files/mentor.pcap)，然后在「统计 → 统计 IP会话信息」中核对两个 IPv4 端点的收发计数。 |
| `py -3 examples/native-practice/replay.py winmerge` | 只读对照 [mentor.txt](../../web/practice/files/mentor.txt) 和 [mentor-revised.txt](../../web/practice/files/mentor-revised.txt)，读出差异行的两个标记。 |
| `py -3 examples/native-practice/replay.py audacity` | 打开 [mentor-tone.wav](../../web/practice/files/mentor-tone.wav)，核对两端静音与中间波形。选择全部音轨，点「分析 → 绘制频谱」，将指针移到主峰附近读取 1000 Hz。 |
| `py -3 examples/native-practice/replay.py stegsolve` | 在 File 菜单打开 [mentor-checker.png](../../web/practice/files/mentor-checker.png)。用右箭头从 Normal Image 切换到 Alpha plane 7 和 Red plane 7，对照全白与黑白棋盘两种结果。 |
| `py -3 examples/native-practice/replay.py imhex` | 用 ImHex 打开 [mentor.png](../../web/practice/files/mentor.png)，核对文件签名及候选模式文件 `png.hexpat`、`png2.hexpat`。 |
| `py -3 examples/native-practice/replay.py lovelyspark` | 用 LovelySpark 0.4.9 打开 [mentor.pcap](../../web/practice/files/mentor.pcap)，在「深度分析」只勾选 UDP，打开唯一的数据包，核对端点和 Hex Dump 中的 `MENTOR-OK`。 |
| `py -3 examples/native-practice/replay.py rviewer` | 用 R-Viewer 查看[棋盘图](../../web/practice/files/mentor-checker.png)的尺寸与显示深度，顺时针旋转一次，对照格数和左上角颜色。 |
| `py -3 examples/native-practice/replay.py resource-hacker` | 用 Resource Hacker 展开[练习字符串表](../../web/practice/files/mentor-string.res)，在 `1 : 1033` 节点读取语言、字符串 ID 和 `MENTOR-OK`。 |
| `py -3 examples/native-practice/replay.py peid` | 用 PEiD 0.95 打开本地编译的[托管类库样本](../../web/practice/files/mentor-dotnet.pe)，从主窗口对照入口点、文件偏移与节名，再点「扩展信息」核对类型。 |
| `py -3 examples/native-practice/replay.py trae` | 在 TRAE CN 空白练习文件逐行键入[两行 Python](../../web/practice/files/mentor-length.py)，保存后打开集成终端，运行脚本核对输出 `9`。 |
| `py -3 examples/native-practice/replay.py vscode` | 在 VS Code 打开[同一份 Python 源码](../../web/practice/files/mentor-length.py)，搜索 `marker`，按 Enter 从第 1 行的定义移到第 2 行的使用位置。 |
| `py -3 examples/native-practice/replay.py ida` | 用 IDA 9.4 打开[像素计数程序](../../web/practice/files/mentor-pixels.pe)，核对 AMD64 PE 类型，按 G 定位 `pixel_count`，按 F5 读出 `return 512`。 |
| `py -3 examples/native-practice/replay.py x64dbg` | 在 x64dbg CPU 页定位[同一程序](../../web/practice/files/mentor-pixels.pe)的入口，单步执行 `mov eax,200`，核对 RIP 指向 `ret` 且 RAX 为 `0x200`。 |
| `py -3 examples/native-practice/replay.py yakit` | 在 Yakit 本地临时项目的 Codec 面板输入[九字节样本](../../web/practice/files/mentor-codec.txt)，分别用 Base64 和十六进制编码，交换输入输出后再解回 `MENTOR-OK`。 |
| `py -3 examples/native-practice/replay.py finalshell-help` | 在 FinalShell 右上角选择「帮助 → 终端使用帮助」，用[题卡](../../web/practice/files/mentor-finalshell-shortcuts.txt)核对终端、命令输入框和列表各自的快捷键。 |

LovelySpark 会在样本旁保存 `mentor.pcap.db.generations/` 和 `mentor.pcap.db.manifest.json`。再次打开同一练习包时，若已经进入结果页，可直接按「数据包 1」及之后的步骤复习，左下 Data → ASCII Preview 可一次读出 `MENTOR-OK`。若要重新配置，可在这个练习包的结果页点击「清除结果并返回分析配置页」。

回放只需要 Python 3 和对应的已安装应用。会查找 Windows 的 Program Files 目录及本机 D 盘的 Program Files。安装在其他位置时，可用 `SEVENZIP_ROOT` 指定 7-Zip 安装目录，`WIRESHARK_ROOT` 指定 Wireshark 安装目录，或用 `CTFTOOLS_ROOT` 指定 TweakPNG、ReHex 和 010 Editor 所在的 CTFtools_all 套件根目录。

CTF-NetA 可通过 `CTF_NETA_ROOT` 指定含 `CTF-NetA.exe` 的启动器目录。

LovelySpark 可通过 `LOVELYSPARK_ROOT` 指定含 `lovelyspark.exe` 的安装目录。ImHex 的便携版入口使用 `CTFTOOLS_ROOT`。

R-Viewer 位于 `CTFTOOLS_ROOT` 下的 R-Studio 套件中。Resource Hacker 可通过 `RESOURCE_HACKER_ROOT` 指定含 `ResourceHacker.exe` 的目录。

PEiD 也位于 `CTFTOOLS_ROOT` 下。练习文件 `mentor-dotnet.pe` 是使用 Windows C# 编译器构建的 x86 类库，包含公开文本常量 `MENTOR-OK` 和前述练习字符串表。入口点读数对应项目提供的这份文件。

TRAE CN 可通过 `TRAE_ROOT` 指定含 `Trae CN.exe` 的目录。回放在系统临时目录创建独立编辑器配置，并为每次练习新建 `ctf-mentor-trae-` 开头的文件夹。终端提示会给出本次脚本的完整路径。输入代码时使用英文半角引号和括号。

VS Code 也使用独立练习配置。入口可识别常规安装目录及本机练习工作区中的便携版，其他位置可通过 `VSCODE_ROOT` 指定含 `Code.exe` 的目录。

Yakit 可通过 `YAKIT_ROOT` 指定含 `Yakit.exe` 的目录。进入本地模式后选择「临时项目」，直接使用窗口顶端的 Codec 双栏。样本文件末尾没有换行，长度恰好为 9 字节。

FinalShell 帮助练习从本机的 `D:\Program Files\finalshell\finalshell.exe` 启动。其他安装位置可用 `FINALSHELL_ROOT` 指定含 `finalshell.exe` 的目录。打开帮助窗后，按「终端」「命令输入框」「列表窗口」三个小标题分别读键位，同一个键在不同位置作用不同。

IDA 9.4 可通过 `IDA_ROOT` 指定含 `ida.exe` 的安装目录。x64dbg 可通过 `X64DBG_ROOT` 指定含 `release/x64/x64dbg.exe` 的目录。两项共用的 PE 来自本项目的 [mentor-pixels.c](../../web/practice/files/mentor-pixels.c)，`pixel_count` 返回宽 32 和高 16 的乘积。构建时使用 x86-64 MinGW GCC、`-O2`、`-nostdlib`，并将 PE 入口设为 `pixel_count`。回放会核对项目样本的 SHA-256，在系统临时目录生成独立的 `mentor-pixels.exe` 副本。IDA 将数据库写入同一临时目录。x64dbg 中每次运行的地址可能变化，可用模块名、当前指令和寄存器值核对步骤。

WinMerge、Audacity 和 StegSolve 的本机入口也使用 `CTFTOOLS_ROOT`。StegSolve 使用安装套件中的 `StegSolve.jar`，通过 `JAVA_HOME` 或 PATH 中的 `javaw.exe` 运行。

JADX 练习使用 1.5.6 版安装包内的 Java 运行环境和 GUI JAR。此机的安装位置是 `D:/MCP/jadx-mcp/jadx-1.5.6`，其他机器可用 `JADX_ROOT` 指定含 `jre` 和 `lib` 的对应目录。
