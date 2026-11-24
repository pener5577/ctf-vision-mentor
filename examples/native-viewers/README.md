# 原生查看器练习

在 Windows 打开项目根目录，从下面选一个回放。终端每次显示当前操作和目的，按 Enter 后打开样本。切到工具窗口完成这一步并读出结果，再回到终端继续。

| 命令 | 屏幕上可以核对什么 |
| --- | --- |
| `py examples/native-viewers/replay.py honeyview` | 在 [PNG 棋盘](../../web/practice/files/mentor-checker.png) 中数出八列四行。按 Tab 显示文件信息，可读出 477B、256 × 128 和 RGB24。 |
| `py examples/native-viewers/replay.py jd-gui` | 打开[练习 JAR](../../web/practice/files/mentor-bytecode.jar)，点开 `practice` 包，再双击 `Marker.class`。右侧 `label()` 的返回值是 `"MENTOR-OK"`。 |
| `py examples/native-viewers/replay.py vscode` | 先在 VS Code 单文件视图读 `mentor.txt` 第 2 行，再用内置比较编辑器读两侧的 `MENTOR-OK` 和 `MENTOR-GO`。网页上的[比较附件](../../web/practice/files/mentor-comparison.zip)包含两份文本，回放直接使用项目中的同名文件。 |

JD-GUI 在本机使用 1.6.6 的应用 JAR 和 Java 8。其他安装位置可以传 `--program "JD-GUI 的 JAR 完整路径"` 和 `--java "javaw.exe 的完整路径"`。Honeyview 与 VS Code 也可用 `--program` 指定可执行文件。设置了 `CTFTOOLS_ROOT` 的机器会从该目录查找 Honeyview 和工具包内的 Java。

VS Code 会在系统临时目录的 `ctf-vision-mentor-code-views` 中保存独立的练习配置，使第二步在同一练习窗口打开比较。首次打开时如果出现欢迎页，点击 `mentor.txt` 标签即可。配套截图显示实际窗口读数，编辑器截图只保留文本区域。
