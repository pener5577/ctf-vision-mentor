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
| `node examples/browser-practice/replay.cjs base64-text` | 解码 `TUVOVE9SLU9L`，看到 `MENTOR-OK` |
| `node examples/browser-practice/replay.cjs base64-unicode` | 将「中文」按 UTF-8 编为 Base64，看到 `5Lit5paH` |
| `node examples/browser-practice/replay.cjs uuencode` | 对 `Cat` 做 UUencode，在输出第一行读到 `#0V%T`，第二行是一个反引号 |
| `node examples/browser-practice/replay.cjs html-entities` | 还原尖括号和与号的 HTML 实体，看到 `<tag> & OK` |
| `node examples/browser-practice/replay.cjs html-to-markdown` | 把含 strong 元素的段落转为 Markdown，看到文字两侧各有两个星号 |
| `node examples/browser-practice/replay.cjs markdown-to-html` | 把带粗体的 Markdown 转为 HTML，核对 p 与 strong 元素 |
| `node examples/browser-practice/replay.cjs json-to-xml` | 将 JSON 的两项 `_text` 转为 XML，读到 marker 为 `MENTOR-OK`、count 为 `3` |
| `node examples/browser-practice/replay.cjs css-pretty` | 展开一行 CSS，在四行样式里核对 color 和 margin |
| `node examples/browser-practice/replay.cjs js-pretty` | 展开一行 JavaScript，看清 return 语句及返回的文字 |
| `node examples/browser-practice/replay.cjs html-pretty` | 展开一行 HTML，看到 section 内两个同级的段落 |
| `node examples/browser-practice/replay.cjs graphemes` | 输入 e、组合尖音符和中，看分隔器怎样将三个码点分成两个字素簇 |
| `node examples/browser-practice/replay.cjs coordinates` | 将给定的十进制坐标 12.5、34.25 转为北纬 12 度 30 分、东经 34 度 15 分 |
| `node examples/browser-practice/replay.cjs cfrs-drawing` | 在 CFRS[] 的黑色画布上画 32 格长的竖线，用两次 R 转向，接着画出直角 |
| `node examples/browser-practice/replay.cjs character-details` | 对比 A 和 Ω 的码点、Unicode 名称 |
| `node examples/browser-practice/replay.cjs character-lists` | 比较 AB中 与 BC中，分别核对左右独有的字母和双方共有的字符 |
| `node examples/browser-practice/replay.cjs roman-counters` | 选择大写罗马计数标记，读到 IV.、IX.、XIV. |
| `node examples/browser-practice/replay.cjs language-subtag` | 输入 Latn，在文字标签结果中找到 Latin |
| `node examples/browser-practice/replay.cjs tupper-graph` | 把 292057776111 变成两列方格，清空数字框，再从图形重算出同一整数 |
| `node examples/browser-practice/replay.cjs multi-encoder` | 输入 HELLO，点击 Encode，在 ROT13 栏读到 URYYB |
| `node examples/browser-practice/replay.cjs logo-interpreter` | 逐字输入 `print 6 * 7`，运行后在画布文字区读到 42 |
| `node examples/browser-practice/replay.cjs tadpole-codec` | 生成 OK 的蝌蚪文，解码后看到 OK，结果字段另带一个末尾空格 |
| `node examples/browser-practice/replay.cjs text-watermark` | 将预制样本放入文本隐水印的提取框，读到字母 A |
| `node examples/browser-practice/replay.cjs chrome-source` | 在 Google Chrome 普通页读到 MENTOR-OK，进入内置源代码视图再找到注释 SOURCE-ONLY-42 |
| `node examples/browser-practice/replay.cjs legacy-encodings` | 将 é 分别转为 UTF-8 和 Windows-1252，读到不同的字节数 |
| `node examples/browser-practice/replay.cjs character-usage` | 查询 Ω，在工具保存的资料里找到 Greek, Modern 与文字名称 Greek |
| `node examples/browser-practice/replay.cjs standard-c` | 在 C 语言函数速查里搜索 strlen，再对照本页列表的用途说明 |
| `node examples/browser-practice/replay.cjs whitelips` | 新建 Whitespace 文件，放入仅含空白的固定指令，运行后读到 A |
| `node examples/browser-practice/replay.cjs regex101-local` | 在随装 PCRE 引擎中输入两位数的正则，核对两个匹配 12 和 34 |
| `node examples/browser-practice/replay.cjs watermark-wasm` | 用公开练习口令嵌入 OK，将输出放入提取框，读回相同的两个字母 |

回放使用现有的 Chrome、Node.js 18+ 和 Playwright 1.48+。Playwright 可以来自项目可访问的 Node 模块目录或 Windows 用户的 npm 全局目录。本机独立版 CyberChef 10.18.8 需要先从桌面快捷方式启动，回放会依次检查 `127.0.0.1` 的 48175 至 48179 端口，找到带有该版启动器标记的服务。

其余工具取自本机的 `CTFtools_all/7z.dist/libdll`。若安装在其他位置，可将环境变量 `CTFTOOLS_ROOT` 设为该套件的根目录。QRazyBox 和 PixelJihad 的预览练习使用 [mentor-qr.png](../../web/practice/files/mentor-qr.png)，PixelJihad 读隐藏文字时使用 [mentor-pixel.png](../../web/practice/files/mentor-pixel.png)。

终端里的“观察”可以直接引用到导师对话或 WP。已有[实测截图](../../web/practice/evidence/)随项目提供，回放只向终端输出本次读数。

位平面练习使用从原 PNG 等比例放大的[蓝橙棋盘格](../../web/practice/files/mentor-checker.png)。两个文字练习共用 [XML 样本](../../web/practice/files/mentor-unicode.xml)，Unicode 转换器取其中 `label` 的文本「中文」。

十项编码和格式转换练习各自打开一个本地工具页面。回放会指出[练习输入](../../web/practice/files/mentor-format-inputs.json)中的字段名，方便手动复现。

字符列表、数学绘图、Logo 和水印等九个练习的输入收在[额外界面样本](../../web/practice/files/mentor-extra-views.json)中。水印字段按 JSON 字符串读取，包含两个不可见字符。

Chrome 双视图使用[练习网页](../../web/practice/files/mentor-chrome-source.html)。回放临时在 127.0.0.1 提供该文件，关闭窗口后结束服务。编码对照、文字查询、C 函数及 Whitelips 的输入在[文字工具样本](../../web/practice/files/mentor-text-tools.json)中。手动复制 Whitespace 指令时，请使用 JSON 解码得到的空格、Tab 和换行。

regex101 和 WebAssembly 文本水印页通过临时的 127.0.0.1 地址加载安装包内的页面与资源。两项共用[固定输入](../../web/practice/files/mentor-browser-inputs.json)。当前安装包带有 regex101 的 PCRE worker。

### 浏览器查找与开发者工具

以下四项使用 Windows 上的 Python 3.10+ 和独立的临时浏览器配置。在项目根目录运行其中一条，在终端按 Enter 显示一步指导，再切到浏览器完成该步。关闭练习窗口后，本次的本地服务会退出。四项共用[双标记练习网页](../../web/practice/files/mentor-browser-controls.html)。

| 命令 | 屏幕上要核对的结果 |
| --- | --- |
| `py examples/browser-practice/native-views.py edge-find` | Edge 右上角从 `1/2` 变为 `2/2`，第二段成为当前匹配。 |
| `py examples/browser-practice/native-views.py firefox-find` | 本机套件内的 Firefox 52.0.2 在底部显示两项匹配，查找序号从 1 变为 2。 |
| `py examples/browser-practice/native-views.py chrome-elements` | Chrome 的 Elements 选中 `strong#practice-marker`，Styles 显示颜色 `#175a78` 和字重 `700`。 |
| `py examples/browser-practice/native-views.py edge-elements` | 从 Edge DevTools 欢迎页进入“元素”，下方“样式”列出所选标记的颜色和字重。 |

若浏览器装在其他目录，在命令末尾加 `--browser "浏览器可执行文件的完整路径"`。查找栏按 Enter 或点下一处箭头都可以继续查找。Chrome 或 Edge 的首次启动界面可能随版本或显示语言而异，可通过 Ctrl+Shift+C 进入元素选择模式。
