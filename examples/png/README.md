# 在 010 Editor 里逐字段读 PNG

用 010 Editor 打开本目录的 `mentor.png`。它是完整的 32 × 16 像素 RGB 图片，文件头与 Python 编辑器练习中的样本一致。将数据标签保留在十六进制视图中。

1. 从 **Scripts → Open Script** 打开同目录的 `NextPngField.1sc`。在脚本编辑器的运行按钮旁选择 `mentor.png` 作为目标，点击运行。
2. 十六进制区会选中一个字段。查看 **Output** 中的本步说明和从文件读出的实际字节，对照左侧的偏移和右侧的字符区。
3. 保留当前选区，点击一次 **Run Script** 前进一个字段。五步依次查看签名、块长度、块类型、宽度和高度。第五步结束后，选区停留在高度上。想从头开始时，单击数据区取消选区再运行。

这是直接在 010 Editor 中运行的固定教学脚本。把工具窗口共享给网页导师，可在任意字段停下，用「下一步」请 AI 解读当前截图。[010 Editor 官方脚本运行指南](https://www.sweetscape.com/010editor/manual/Running.htm)
