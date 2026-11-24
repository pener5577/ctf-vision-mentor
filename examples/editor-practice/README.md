# 在编辑器中核对字符串长度

这些练习使用项目中的两行代码。先在编辑区读出字符串和求长度的表达式，再决定到哪里看结果。打开 [Python 样本](../../web/practice/files/mentor-length.py)或 [PowerShell 样本](../../web/practice/files/mentor-length.ps1)可以直接跟练。

在项目根目录运行下列命令。终端每次显示一步，切到编辑器做完该步，再返回终端按 Enter。安装位置不同时可以在命令末尾加 `--program "可执行文件的完整路径"`。

| 命令 | 应当能在屏幕上核对的操作 |
| --- | --- |
| `py examples/editor-practice/replay.py emeditor` | 在 EmEditor 的 `mentor-length.py` 标签中找到两行代码，拖选整行 `print(len(marker))`。 |
| `py examples/editor-practice/replay.py idle` | 从 Python 3.14 的 IDLE 编辑窗口按 F5，在 IDLE Shell 中读到 `9`。 |
| `py examples/editor-practice/replay.py pythonwin` | 点击 Run，核对 Run Script 对话框的文件和 No debugging，转到 Interactive Window 读 `9`。 |
| `py examples/editor-practice/replay.py ise` | 在 Windows PowerShell ISE 的脚本区读取 `$marker.Length`，点击运行脚本，再从下方控制台读到 `9`。 |

IDLE Shell 和 PowerShell ISE 的结果图用灰条遮住本机文件路径，保留原窗口中的运行提示和数值。
