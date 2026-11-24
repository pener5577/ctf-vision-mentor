# Windows 可见终端练习

在 Windows 项目根目录运行下列任一命令。窗口会先说明当前要找的内容并打印命令，按 Enter 后交给相应的 Windows 程序执行。

| 命令 | 实际操作 |
| --- | --- |
| `py -3 examples/windows-terminal/replay.py rizin` | 用 Rizin 读取自制 [mentor-pixels.pe](../../web/practice/files/mentor-pixels.pe) 的架构、位数及程序入口的两个地址。其他安装位置可用 `--program` 指定 `rizin.exe`。 |
| `py -3 examples/windows-terminal/replay.py powershell` | 用 Windows PowerShell 查看 `mentor.png` 的长度，再读前八个字节。 |
| `py -3 examples/windows-terminal/replay.py cmd` | 用命令提示符的 `findstr` 找标记的行号，再用 `fc` 对比两份文本。 |

也可以在[练习文件目录](../../web/practice/files/)手动输入屏幕上的命令。命令提示符练习使用 `mentor-comparison.zip` 中的两份文本；`fc` 查到差异时的退出码为 1。
