# CTF 视觉导师工具总表

**收录范围是所有能通过可见界面处理 CTF 题目、附件或分析结果的工具。** 桌面软件、浏览器页面及开发者工具、编辑器、WSL 图形窗口、可见终端都在范围内。使用频率只决定以后先验证哪一款。同一套件中的工具若有不同的操作界面，分别保留入口。

基础来源清点更新于 2026-11-24。本机依据包括安装记录、指向现存文件的快捷方式、工具包里的程序与页面、WSL 应用菜单及命令入口。CTF-os 虚拟机按官方 Windows Beta 清单收录。下列状态说明工具从哪里找到；能否在某个版本执行具体视觉操作，留到该工具验收时记录。

## 查工具覆盖进度

在项目根目录运行 `py inventory/coverage.py`，可看到具名工具和环境的总数、各状态数量、练习条数以及独立截图数。macOS 或 Linux 把 `py` 换成 `python3`。统计采用桌面及官方来源、工具包文件和实测证据。[具名工具来源](inventory/tool-sources.csv) · [候选文件表](inventory/gui-candidates.csv) · [文件身份依据](inventory/candidate-identities.csv) · [实测记录](web/practice/verified.json)

| 想核对的内容 | 命令 |
| --- | --- |
| 哪些工具已留下操作和界面读数 | `py inventory/coverage.py --status verified --list` |
| 用户点名的工具还有哪些只有入口 | `py inventory/coverage.py --scope named --status found --list` |
| CTF-os 官方分类表的覆盖 | `py inventory/coverage.py --scope official-tools --list` |
| 哪些发行环境有本机或来宾依据 | `py inventory/coverage.py --scope official-env --list` |
| 在本机 WSL 终端里实际演示过哪些工具 | `py inventory/coverage.py --scope wsl --status verified --list` |
| 一个名称的各平台入口、来源和实测截图 | `py inventory/coverage.py --tool "JADX GUI"` |
| 已确认受阻的条目 | `py inventory/coverage.py --status blocked --list` |
| 仅有官方名称的条目 | `py inventory/coverage.py --status official --list` |
| 工具包每个候选文件的角色、标准名称、原始路径和判断依据 | `py inventory/coverage.py --candidates` |

**已练习**需要在实测记录中找到实际操作、界面读数和可以打开的证据文件。同一工具可以有多条练习。**仅发现**表示已有工具文件、桌面快捷方式、可见终端命令、离线页面或具名清点记录。**受阻或宿主未配置**保留已知的许可证、文件或版本问题，具体原因可以用 `--tool` 查询。**仅有官方名称**表示缺少可以独立确认该名称的本机或来宾依据。例如发行表写的是 LovelyMem，本机发现的 LovelymemLuxe 和 lovelymem.v3 各自保留一个入口。

桌面来源是 2026-11-24 对「CTF-OS 工具」目录内《工具索引.csv》的清点，台账保存了 226 个快捷方式的相对路径。《CTF-OS官方清单对照.csv》将发行表中的组合项展开成 73 行，Z3 同时出现在两个分类，按名称合为一项。Windows 开发环境与 WSL 发行环境另有 12 个来源行。全表包含图形应用、网页、可见终端命令、库和环境组合。[CTF-os Windows Beta 发行清单](https://github.com/ProbiusOfficial/CTF-OS/blob/main/README_OpenBeta.md)

`--candidates` 为每个原始文件保留一行。确认是工具主界面或同款入口时，按标准名称和已核实别名合并，同一工具只计一次。尚无练习记录的新工具归到「仅发现」。助手进程、安装器、文档入口和待辨认项按文件角色列在候选清单中。运行 `py inventory/coverage.py --tool "R-Studio"` 可以在同一工具下对照主程序、便携入口、随附组件和帮助查看器。

新增实测只需在实测记录里登记样本、步骤、读数和截图。新工具名称随实测自动进入统计；已有工具的另一种拼写可在来源表的「已核实别名」补充。WSL 终端实测截图沿用 `evidence/wsl-*.png` 命名。WSL 的统计只计算在该终端留下的练习。例如 JADX GUI 同时在 Windows 和 WSL 有入口，一次 Windows 演示计入工具总进度。查看 `--tool WSL` 可以单独读出在 WSL 里演示的各个命令。

## 逐项实测用的练习文件

每个入口都可以在本机重做练习。选择[原生应用](examples/native-practice/README.md)、[浏览器工具](examples/browser-practice/README.md)或 [WSL 可见终端](examples/wsl-practice/README.md)，按对应说明逐步核对窗口里的读数。

JD-GUI、Honeyview 和 VS Code 文件比较的启动方法见[原生查看器练习](examples/native-viewers/README.md)。

WinHex 21.9 的偏移练习也在原生查看器中。进制和像素数换算可在[三款计算器界面](examples/calculators/README.md)重复操作，Windows 上的文本比较与字节读取见[命令提示符和 PowerShell 练习](examples/windows-terminal/README.md)。

| 工具 | 本地样本 | 已核对的界面结果 |
| --- | --- | --- |
| 7-Zip File Manager | [mentor.zip](web/practice/files/mentor.zip) | 根目录只有 `mentor.txt`，原始大小 43 字节。 |
| Wireshark | [mentor.pcap](web/practice/files/mentor.pcap) | 显示过滤器 `udp.dstport == 4242` 命中 1 包。UDP 负载为 9 字节，字符区显示 `MENTOR-OK`。 |
| CTF-NetA | [mentor.pcap](web/practice/files/mentor.pcap) | 「统计 IP会话信息」列出了两个 IPv4 端点，一端发出 1 包、60 字节，另一端收到同一个包。 |
| TweakPNG | [mentor.png](web/practice/files/mentor.png) | 三个数据块依次为 IHDR、IDAT、IEND，图像尺寸为 32 × 16。 |
| 010 Editor | [mentor.png](web/practice/files/mentor.png) | 选中了偏移 `0x10` 的四字节宽度字段，按大端读取为 32。 |
| ReHex | [mentor.txt](web/practice/files/mentor.txt) | 十六进制字节 `4D` 对应的 ASCII 标记从偏移 `0x20` 开始。 |
| JADX GUI | [mentor-bytecode.jar](web/practice/files/mentor-bytecode.jar) | 反编译视图中 `practice.Marker.label()` 直接返回 `"MENTOR-OK"`。 |
| WinMerge | [mentor-comparison.zip](web/practice/files/mentor-comparison.zip) | 两份文本只有一行差异，左侧为 `MENTOR-OK`，右侧为 `MENTOR-GO`。 |
| Audacity | [mentor-tone.wav](web/practice/files/mentor-tone.wav) | 频谱峰值栏显示 1000 Hz、−8.8 dB。 |
| StegSolve | [mentor-checker.png](web/practice/files/mentor-checker.png) | Alpha plane 7 为白色，Red plane 7 呈八列四行黑白棋盘格。 |
| ImHex | [mentor.png](web/practice/files/mentor.png) | 文件头的前八字节为 PNG 签名，「接受模式」列出 `png.hexpat` 和 `png2.hexpat`。 |
| LovelySpark | [mentor.pcap](web/practice/files/mentor.pcap) | UDP 源端口 40000、目的端口 4242，Data 下的 ASCII Preview 显示九字节的 `MENTOR-OK`。 |
| Brainfuck Visualizer | [mentor-letter.bf](web/practice/files/mentor-letter.bf) | 输入 `@` 后逐步执行，首个存储格显示 65，输出区显示 `A`。 |
| 迷宫解决器 v2 | [mentor-maze.txt](web/practice/files/mentor-maze.txt) | 5 × 7 的迷宫在解决方案区显示十步路线 `ddddssaaaa`。 |

表中列出供逐项测试使用的材料。每项已完成的操作、当时的读数和对应截图见[实测操作记录](web/practice/verified.json)。

## 本次点名的工具

| 工具或入口 | 可在屏幕上观察的内容 | 本机核对结果 |
| --- | --- | --- |
| CTF-NetA | CTF 流量题中的数据包和分析结果 | CTF-NetA-V2 目录内有 CTF-NetA.exe |
| LovelySpark（lovelyspark） | 流量取证中的抓包分析 | lovelyspark.exe，产品版本 0.4.7 |
| LovelymemLuxe | 内存镜像分析、结果表与详情 | LovelymemLuxe.exe，产品版本 2.5.0 |
| lovelymem.v3 | 内存镜像分析，保留本版本单独的界面入口 | lovelymem.v3.exe，产品版本 3.1.0。与上一项同属 Lovelymem Luxe |
| MMSSTV | 慢扫描电视（SSTV）音频的图像解码和接收画面 | MMSSTV 1.13A 的开始菜单和程序均在 |
| JADX GUI（jadx-gui） | APK 或 DEX 的包、类、资源与反编译代码 | Windows 工具包中有 jadx-gui.exe，本机 Kali 中也有 jadx-gui |
| Google Chrome（谷歌浏览器）及 DevTools | 题目页面、DOM、样式、脚本和已有网络记录 | Chrome 快捷方式指向 chrome.exe。页面与 DevTools 分别作为可观察界面 |
| 本机 WSL 2 | Kali 终端、终端编辑器和 WSLg 应用窗口 | 默认发行版 kali-linux，另登记 docker-desktop；两者均为 WSL 2 |

工具用途可参见 [CTF-NetA 作者项目](https://github.com/Arinue/CTF-NetA)、[LovelyMem 作者项目](https://github.com/Tokeii0/LovelyMem) 和 [JADX 作者项目](https://github.com/skylot/jadx)。

## Windows 本机与便携工具包

每行列出可辨认的工具名称。发行版和入口有实际区别时分别标注。同一工具可以用于多个题型。

两个工具包的原始索引共有 376 条文件线索，涵盖 Windows 窗口程序、含图形库的可启动 JAR 和交互网页。项目用快捷方式的实际目标、产品元数据、窗口标题、宿主对组件的直接引用或相同文件的哈希确认归属。当前可逐项复核，证据不足的文件保留为「待辨认」。[原始候选文件索引](inventory/gui-candidates.csv) · [文件身份依据](inventory/candidate-identities.csv)

| 用途 | 已识别的界面、工具与独立入口 |
| --- | --- |
| 写代码、查看源码与对比结果 | Cursor 3.27.22、TRAE CN 3.4.17、IntelliJ IDEA、Android Studio、EmEditor、PowerShell ISE、PythonWin、Git GUI、gitk、WinMerge。Visual Studio Code 已有便携版桌面入口 |
| 浏览器与网页分析 | Google Chrome 和 DevTools、Microsoft Edge 和 DevTools、Firefox（含定制启动入口）、360 极速浏览器 |
| HTTP、抓包与会话分析 | Burp Suite、Yakit、Wireshark、CTF-NetA、LovelySpark、Fiddler、FiddlerCap、Reqable、NETworkManager、NetAnalyzer、Stratoshark、TCPView |
| 内存、磁盘、注册表及文件取证 | LovelymemLuxe、lovelymem.v3、WinHex、R-Studio 数据恢复与 R-Viewer、Registry Explorer、RegRipper 的 rr.exe、AlternateStreamView、NTFS Streams Editor、VeraCrypt、Process Explorer、VMMap、DebugView |
| 十六进制与文件结构 | 010 Editor、WinHex、ImHex、REHex、TweakPNG |
| 程序识别、逆向与调试 | IDA Pro、x64dbg、x32dbg、Detect It Easy、Cutter、PEiD、PEview、PE Tools、XVolkolak、FeatureLibEditor |
| .NET、Java、Android、Python 附件 | dnSpy、ILSpy、JD-GUI、JADX GUI、Android Killer、Easy Python Decompiler、JConsole、VisualVM、Java Mission Control |
| 图片、隐写、二维码与拼图 | Stegsolve、GIMP、Honeyview、Puzzle Solver、SilentEye、OpenPuff、OurSecret、Free File Camouflage、JPHSwin、wbStego4、WaterMark、Xsteg、QRazyBox、二维码读取器、PixelJihad、猫脸变换、imageIN |
| 无线电、音频、视频与频谱 | MMSSTV、Audacity、Adobe Audition、Sonic Visualiser、DeepSound、Coagula Light、Kinovea、Audio Repeater、ffmpeg-script |
| 编码、数学与数据转换 | CyberChef（离线网页）、ToolsFx、ECCTool、Qalculate! 的 GTK 和 Qt 窗口、zero-width-web、正则表达式工具。可以在编辑器终端中展示 Python、Z3、YAFU、OpenSSL 的输入与结果 |
| 串口、设备与协议 | SerialTools、SSCOM、TCPCOM、UARTTest、报文解析器、规约查看器 |
| 文件、文档、搜索与 OCR | 7-Zip File Manager、Everything、Anytxt Searcher、Umi-OCR、文件资源管理器、DocumentTools、WPS Office、Word、Excel、PowerPoint、OneNote、Typora |
| 截图、图像标注、录制与回放 | PixPin、Windows 截图工具、画图、画图 3D、照片、录音机、Windows Media Player、OBS Studio |
| 终端、远程文件及环境 | Windows PowerShell、命令提示符、Git Bash、MSYS2／mintty、WSL 和 WSL Settings、FinalShell、PuTTY、Pageant、PuTTYgen、MobaXterm、XTerminal、WinSCP、远程桌面连接、RealVNC Viewer、VMware Workstation Pro／Player、Docker Desktop、雷电模拟器 |
| 数据库、网络环境与系统证据 | Navicat Premium、Clash Verge、Proxifier、事件查看器、任务管理器、资源监视器、性能监视器、注册表编辑器、计算机管理、火绒日志、Windows 计算器 |
| 综合工具箱入口 | CTF-BTFly A／B、ctftools-all-in-one V8.8 Beta、天狐工具箱社区版 V4.0。套件中已辨认的独立工具按上面的内容另列，例如天狐中的 Fiddler 和 Reqable |

Foremost、Volatility、MemProcFS、TShark、FFmpeg、ffprobe、Apktool、Rizin、7z 等也可配合可见终端教学。终端中的程序按其实际交互方式登记，图形前端可以作为另一项独立入口。

## 本机 WSL

| 入口 | 已确认的本机内容 |
| --- | --- |
| Kali 终端 | 默认发行版 kali-linux（WSL 2）。Shell 中可以观察命令、工作目录、标准输出与报错 |
| Kali 终端里的交互界面 | Vim、Neovim、htop 有 Linux 菜单登记。GDB、gdb-multiarch、radare2 有实际命令入口 |
| WSLg 图形应用 | ImageMagick 的 display 有菜单项，Windows 开始菜单也有对应 WSLg 入口。Ghidra 和 JADX GUI 在 Kali 中有启动命令。检查时存在 WSLg 挂载目录 |
| 终端里的分析与编程工具 | 已查到 Python 3、GCC、Git、file、strings、xxd、TShark、OpenSSL、Z3、Binwalk、ExifTool、FFmpeg、Apktool、QEMU |
| Docker Desktop | docker-desktop 是本机另一个已登记的 WSL 2 发行版，图形管理入口为 Docker Desktop |

## CTF-os 官方发行清单

以下为官方 Windows Beta 所列的工具，用来补足虚拟机侧的覆盖范围。表中“官方列出”只说明镜像发布方提供了该名称。不同版本、同名工具、WSL 子系统与宿主机入口可据此对照。[CTF-os 官方清单](https://github.com/ProbiusOfficial/CTF-OS/blob/main/README_OpenBeta.md)

| 官方分类 | 工具或入口 |
| --- | --- |
| 系统、环境与截图 | PHPStudy、PixPin、Dism++、Everything、分区助手、软媒魔方 |
| Web 与 Java 工具 | Yakit、Burp Suite、jar-analyzer。官方亦列 Behinder、Godzilla 和 Ysoserial，后者为命令行条目 |
| 文件结构 | ImHex、010 Editor |
| 图像、隐写与 MISC | TweakPNG、stegdetect for Windows、WaterMark、随波逐流 CTF 编码工具、随波逐流 OCR、CTFCrackTools、Puzzle Solver。随波逐流编码图作为工具内的参考资料 |
| 流量、内存、磁盘取证 | Wireshark、LovelyMem、BlueTeamTools、Passware Kit Forensic、Autopsy、WinHex、X-Ways Forensics；Volatility 2／3 可通过终端观察 |
| 密码学 | CTF AES 工具、国密 SM4 工具、轩禹 CTF RSA 工具。该发行表未细分这三款的界面版本。Ciphey、Z3、SageMath 可通过终端观察 |
| 二进制与调试 | IDA Pro、x64dbg、Exeinfo PE、dnSpy、dnSpyEx、Ghidra、Resource Hacker、OllyDbg、WinDbg、Cheat Engine。LuaDec 可通过终端观察 |
| Android | GDA、JADX GUI，以及在终端中使用的 ADB |
| 专项安全分析工具 | 官方另列 Struts2、ThinkPHP GUI、thinkphp_gui_tools、ShiroExploit 等套件名，保留作软件资产登记 |
| 发行镜像内的 Linux 环境 | Ubuntu 22.04.3、Arch Linux、WSLg；Vim、GDB／gdb-multiarch、Git、GCC、QEMU、SageMath 等按实际终端或显示窗口登记 |
