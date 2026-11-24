# 在 Puzzle Solver 中统计两种颜色

打开 PuzzleSolver-Pro 2.1.8，从“图像处理”选择 `FrequencyColor`。本机的 `PuzzleSolver.exe` 启动时提示无法加载 `python3.dll`。软件包自带的 `Byxs20-Data/debug.cmd` 可以打开同一个界面；在项目根目录运行下面的命令会使用已验证的备用入口。

```powershell
.\examples\puzzle-solver\start.ps1
```

安装在其他目录时，在命令后追加 `-InstallDir "软件安装目录"`。

1. 点击左下角“打开图片”，选择[蓝橙棋盘样本](../../web/practice/files/mentor-checker.png)。预览中有四行、八列方格。右侧此时只有“颜色”“频次”“频率 %”等列名。[输入截图](../../web/practice/evidence/puzzle-frequency-input.png)
2. 保持默认选项，点击“颜色统计”。右侧第一行的蓝色色值是 `(38, 156, 224)`，第二行的橙色是 `(242, 123, 51)`。两行的频次均为 `16384`，频率均为 `50.0`。[结果截图](../../web/practice/evidence/puzzle-frequency-table.png)

样本共有 `256 × 128 = 32768` 个像素。两行频次相加恰好等于总像素数，符合蓝橙各占一半的预览。
