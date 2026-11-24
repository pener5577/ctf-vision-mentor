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

OpenSSL 练习使用 `mentor-comparison.zip` 中的两份文本。项目目录内已包含这两个文件，直接运行即可。TShark 练习读取本地的单包样本 `mentor.pcap`。
