# 计算器的图形界面练习

这三个入口使用同一张 [32 × 16 的 RGB 样本图](../../web/practice/files/mentor.png)。在 Windows 的项目根目录运行相应命令。按 Enter 打开计算器，再按提示操作实际界面。

| 命令 | 读数 |
| --- | --- |
| `py examples/calculators/replay.py windows` | 在程序员模式把十六进制 20 转成十进制 32，乘以图高得到 512。 |
| `py examples/calculators/replay.py gtk` | 算出 512 个像素，再算出原始 RGB 像素的 1536 字节。 |
| `py examples/calculators/replay.py qt` | 将包含 512 个比特的单个位平面换算为 64 字节。 |

Qalculate 安装在其他位置时，可使用 `--program` 指定 GTK 或 Qt 可执行文件。
