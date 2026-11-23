# CTF 视觉导师工具清单

这份清单用于决定导师要覆盖哪些工具。第一批保留使用者点名的八款 CTF 工具和三个编辑器，再加上抓包、编码转换和 Python 运行环境。后备工具按题型收录，便于决定下一批要接哪一款。列入清单只说明教学范围，视觉操作的实现和验收另计。

## 建议第一批

| 题型或任务 | 工具 | 后续教学关注点 | 本机依据 |
| --- | --- | --- | --- |
| 写分析代码 | Cursor、TRAE CN、Visual Studio Code | 在真实编辑器中读题、逐行写出分析脚本 | Cursor 3.27.22、TRAE CN 3.4.17 有安装记录。常用环境中的 VS Code 入口待确认 |
| 运行分析代码 | Python 3 | 在终端运行刚写的代码，核对输出 | 有 Python 解释器和 Windows 启动器 |
| 文件结构 | 010 Editor、WinHex | 观察文件签名、偏移、字段长度和字节序 | 工具包有两款程序，已识别 010 Editor 15 |
| 图片隐写 | Stegsolve | 观察颜色通道和位平面 | 工具包有 Stegsolve.jar |
| 逆向与调试 | IDA Pro、x64dbg（含 x32dbg） | 阅读反汇编、辨认函数，在练习程序中观察寄存器变化 | IDA Professional 9.4 有安装记录，两个调试器的快捷方式均指向实际程序 |
| Web 流量 | Burp Suite、Yakit | 对照已记录的 HTTP 请求、响应、头部和正文 | 工具包有 Burp Suite 2025.6.3 的 JAR，Yakit 1.4.9-925 有安装记录 |
| 网络取证 | Wireshark | 阅读题目给定的抓包，按协议和时间查看会话 | Wireshark 4.7.2 有安装记录 |
| 编码与数据转换 | CyberChef | 逐次观察输入、变换及输出，解释字节和文本的对应关系 | 找到可离线使用的 HTML，包括 10.18.8 |
| 终端与远程文件 | FinalShell | 认识远程工作目录、文件和已有终端输出 | 桌面快捷方式指向实际程序 |

## 本机已找到的后备工具

| 题型或任务 | 图形界面或教学入口 | 可配合展示的命令行工具 |
| --- | --- | --- |
| 音频与视频 | Audacity，看波形和频谱 | FFmpeg、ffprobe，读取媒体和流的信息 |
| 压缩包和文件对比 | 7-Zip、WinMerge、ImHex | 7z、Foremost |
| 程序识别与分析 | Detect It Easy、dnSpy | GDB、Rizin |
| Android 附件 | JADX GUI | Apktool |
| 密码学与数学 | 在编辑器中编写可读的推导或验证脚本 | Z3、YAFU、OpenSSL、Qalculate! 的 qalc |
| 内存与文件系统取证 | 按题目选用内存映像查看工具 | MemProcFS、Volatility（找到 vol.py，版本待确认） |
| 抓包辅助 | Wireshark | TShark |
| 加密卷练习 | VeraCrypt | — |

本机盘点依据包括已安装应用记录、指向现存程序的快捷方式，以及工具包中的 EXE、JAR、HTML 和脚本。本表记录的是软件在哪个环境能找到，逐工具验收另行记录。

## CTF-os 官方清单补充

虚拟机部分按 CTF-os 官方 Windows Beta 发布清单选型。官方也列有 IDA Pro、x64dbg、010 Editor、WinHex、Burp Suite、Yakit、Wireshark、ImHex、dnSpy、JADX GUI 和 Z3，这些与上文合并。下面列出能增加教学内容的工具和环境。[CTF-os 官方工具清单](https://github.com/ProbiusOfficial/CTF-OS)

| 可补充的题型 | 官方列出的候选工具 |
| --- | --- |
| PNG 块结构、拼图 | TweakPNG、Puzzle Solver |
| 磁盘与内存取证 | Autopsy、X-Ways Forensics、LovelyMem、Volatility 3 |
| 桌面二进制分析 | Ghidra、WinDbg、Resource Hacker |
| 密码学与数学 | SageMath（WSL） |
| 移动端与跨架构调试 | ADB、gdb-multiarch、QEMU |
| 本地编译与代码练习 | GCC、Vim（WSL） |

同一个工具在两处出现时只排一次。后续逐个定视觉操作时，再为界面有差别的版本分别记录。
