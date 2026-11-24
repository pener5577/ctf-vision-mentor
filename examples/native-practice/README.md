# 原生工具逐步练习

在 Windows 的项目根目录执行下列任一命令。第一次回车后会启动对应应用。CTF-NetA 从启动器进入主程序，再手动选文件。其余入口随启动打开项目样本。后续每一步都在终端给出要查看的位置，当前窗口的实际读数由操作者核对并记下。回到终端按 Enter 继续，Ctrl+C 可结束提示。应用窗口可留作复盘。

| 命令 | 练习 |
| --- | --- |
| `py -3 examples/native-practice/replay.py 7zip` | 用 7-Zip File Manager 打开 [mentor.zip](../../web/practice/files/mentor.zip)，读归档的条目数、文件名和原始大小。 |
| `py -3 examples/native-practice/replay.py tweakpng` | 用 TweakPNG 打开 [mentor.png](../../web/practice/files/mentor.png)，沿数据块列表找到 IHDR 并核对图像尺寸。 |
| `py -3 examples/native-practice/replay.py wireshark` | 用 Wireshark 读取 [mentor.pcap](../../web/practice/files/mentor.pcap)，初始视图按 UDP 目的端口 4242 过滤并定位第 1 帧。 |
| `py -3 examples/native-practice/replay.py rehex` | 用 ReHex 打开 [mentor.txt](../../web/practice/files/mentor.txt)，沿字符区读出 `MENTOR-OK`，再从左侧偏移定位标记的首字节。 |
| `py -3 examples/native-practice/replay.py jadx` | 用 JADX GUI 打开 [mentor-bytecode.jar](../../web/practice/files/mentor-bytecode.jar)，定位 `practice.Marker`，查看 `label()` 的返回值。 |
| `py -3 examples/native-practice/replay.py 010-width` | 用 010 Editor 只读打开 [mentor.png](../../web/practice/files/mentor.png)，从偏移 `0x10` 的四字节选区核对 PNG 的宽度，再从紧随的四字节读取高度。 |
| `py -3 examples/native-practice/replay.py ctf-neta` | 在启动器点「一键启动」，在主程序手动选取 [mentor.pcap](../../web/practice/files/mentor.pcap)，然后在「统计 → 统计 IP会话信息」中核对两个 IPv4 端点的收发计数。 |

回放只需要 Python 3 和对应的已安装应用。会查找 Windows 的 Program Files 目录及本机 D 盘的 Program Files。安装在其他位置时，可用 `SEVENZIP_ROOT` 指定 7-Zip 安装目录，`WIRESHARK_ROOT` 指定 Wireshark 安装目录，或用 `CTFTOOLS_ROOT` 指定 TweakPNG、ReHex 和 010 Editor 所在的 CTFtools_all 套件根目录。

CTF-NetA 可通过 `CTF_NETA_ROOT` 指定含 `CTF-NetA.exe` 的启动器目录。

JADX 练习使用 1.5.6 版安装包内的 Java 运行环境和 GUI JAR。此机的安装位置是 `D:/MCP/jadx-mcp/jadx-1.5.6`，其他机器可用 `JADX_ROOT` 指定含 `jre` 和 `lib` 的对应目录。
