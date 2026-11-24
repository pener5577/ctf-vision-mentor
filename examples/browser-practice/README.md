# 浏览器工具逐步回放

从项目根目录打开终端，选择下面的一条命令。它会打开一个独立的 Chrome 窗口。每一步先在终端说明操作和目的，按一次 Enter 执行该步，再读回界面结果。最后一屏会一直保留到再次按 Enter。Ctrl+C 可随时结束回放。

| 命令 | 可以观察到什么 |
| --- | --- |
| `node examples/browser-practice/replay.cjs qrazybox` | 新建项目，导入二维码，核对版本，切换模式并读出 `MENTOR-OK` |
| `node examples/browser-practice/replay.cjs pixeljihad` | 选择同一张二维码图片，看到文件名和预览，再核对图像尺寸为 290 × 290 |
| `node examples/browser-practice/replay.cjs pixeljihad-read` | 选择带练习消息的 PNG，在自动出现的 Hidden message 区读到 `MENTOR-OK` |
| `node examples/browser-practice/replay.cjs cyberchef` | 在 Input 输入 `MENTOR-OK`，搜索并双击 To Hex，核对九个输出字节 |
| `node examples/browser-practice/replay.cjs caesar` | 在密码机器 v1.0 中将位移设为 1，核对密文 `NFOUPS-PL` 并解回原文 |
| `node examples/browser-practice/replay.cjs emoji-aes` | 使用公开练习口令 `mentor-practice`，把 `MENTOR-OK` 转成表情密文，再解回原文 |
| `node examples/browser-practice/replay.cjs zero-width` | 生成可见文字为 `Practice note` 的样本，解码时分别读到可见文字和 `MENTOR-OK` |
| `node examples/browser-practice/replay.cjs image-lsb` | 用左箭头依次对照 Alpha、Blue、Green 的第 2 位，观察白色、黑色和黑白棋盘格 |
| `node examples/browser-practice/replay.cjs xml-to-json` | 输入两项 XML 子元素，从转换结果中核对文字所在的 JSON 字段 |
| `node examples/browser-practice/replay.cjs unicode-codepoints` | 输入「中文」，对照两个 Unicode 码点和六个 UTF-8 字节 |
| `node examples/browser-practice/replay.cjs brainfuck-visualizer` | 单步执行[四条指令](../../web/practice/files/mentor-letter.bf)，观察存储格，输入 `@` 并读回输出 `A` |
| `node examples/browser-practice/replay.cjs maze-solver` | 在[五行迷宫](../../web/practice/files/mentor-maze.txt)里核对起终点，从结果区读出方向键序列 |

回放使用现有的 Chrome、Node.js 18+ 和 Playwright 1.48+。Playwright 可以来自项目可访问的 Node 模块目录或 Windows 用户的 npm 全局目录。本机独立版 CyberChef 10.18.8 需要先从桌面快捷方式启动，回放会依次检查 `127.0.0.1` 的 48175 至 48179 端口，找到带有该版启动器标记的服务。

其余工具取自本机的 `CTFtools_all/7z.dist/libdll`。若安装在其他位置，可将环境变量 `CTFTOOLS_ROOT` 设为该套件的根目录。QRazyBox 和 PixelJihad 的预览练习使用 [mentor-qr.png](../../web/practice/files/mentor-qr.png)，PixelJihad 读隐藏文字时使用 [mentor-pixel.png](../../web/practice/files/mentor-pixel.png)。

终端里的“观察”可以直接引用到导师对话或 WP。已有[实测截图](../../web/practice/evidence/)随项目提供，回放只向终端输出本次读数。

位平面练习使用从原 PNG 等比例放大的[蓝橙棋盘格](../../web/practice/files/mentor-checker.png)。两个文字练习共用 [XML 样本](../../web/practice/files/mentor-unicode.xml)，Unicode 转换器取其中 `label` 的文本「中文」。
