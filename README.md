# CTF 视觉导师

在学习者点「下一步」时，根据工具窗口里看得见的内容讲解一个动作。你可以从本机的图文练习开始，也可以把自己正在用的工具窗口交给导师看一帧。练习结束后可导出带截图的 WP。

在已安装本技能的 Codex 对话里，说 **「手搓解题」** 或 **「指导解题」** 并附上题目、文件路径或截图。导师会先查本机工具入口和已有实测步骤，再说明这道题第一步用哪个工具、看哪里。[技能说明](SKILL.md) · [工具清单](TOOLS.md)

**有题目，还是已有 WP？** 工作台的 **题目解题** 和 **WP 复现** 都可以从一段文字开始。即使 WP 只写了“从文件头读出宽高”，没有写用什么软件，工作台也可以把它转换成工具操作卡。转换在本机完成，不消耗模型 token。

## 快速开始

### Windows 10/11 x64：不用安装 Python

| 想怎么用 | 下载与启动 |
| --- | --- |
| **安装到电脑**（推荐） | 下载 [v0.9.0 Windows x64 安装包](https://github.com/pener5577/ctf-vision-mentor/releases/download/v0.9.0/ctf-vision-mentor-v0.9.0-windows-x64-setup.exe)，双击安装，从开始菜单打开 **CTF Vision Mentor**。只为当前用户安装。 |
| **免安装或放到 U 盘** | 下载 [v0.9.0 Windows x64 便携 ZIP](https://github.com/pener5577/ctf-vision-mentor/releases/download/v0.9.0/ctf-vision-mentor-v0.9.0-windows-x64-portable.zip)，先**全部解压**，再双击 `CTFVisionMentor.exe`。不要单独移动 EXE 或删除旁边的 `_internal` 文件夹。 |

双击 EXE 直接进入 **CTF 视觉导师 · 桌面工作台**，不打开默认浏览器。Windows 窗口内嵌 WebView2，只连接本次启动的回环服务；关闭窗口即停止服务。若系统缺少 [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)，请安装微软的 Evergreen Runtime 后重试。旧版 v0.5.2 的 EXE 是浏览器启动器，不包含这个桌面窗口。

第一次使用，点 **工作区 → 打开示例文件夹**。在「WP 复现」导入其中的 `reference.md`，再在第一张卡选择同目录的 `mentor.png` 演示读取尺寸。**离线学习不用密钥、不耗模型 token**。菜单里的 **我的路径设置** 可登记个人目录；导出记录时使用系统保存对话框。

![Windows 便携版实际窗口，顶部是原生「工作区」菜单](docs/screenshots/windows-desktop-workbench.png)

安装程序**未做代码签名**。用 PowerShell 的 `Get-FileHash -Algorithm SHA256 -LiteralPath '下载的文件名'` 与同一发行版的 `SHA256SUMS.txt` 比对。需要从源码构建 EXE 时见[Windows 构建说明](packaging/windows/README.md)。

### macOS、Linux 或从源码运行

在[最新发布页](https://github.com/pener5577/ctf-vision-mentor/releases/latest)下载源码包（不是 Windows 便携 ZIP）并解压，或用 Git 克隆本仓库。进入能看到 `mentor.py` 的目录，在终端使用 Python 3.9 或更高版本启动网页。浏览练习只需 Python 标准库，不用安装 Node.js 或配置模型。

```powershell
py -3 mentor.py
```

打开 [本机导师](http://127.0.0.1:8765)。在「当前工具」选 **Burp Suite**，展开 **查看实测操作**，就能看到在 Decoder 输入 Base64、选解码格式、读原文和核对十六进制的实测截图。浏览这些练习无需模型密钥。在 macOS 或 Linux 中使用 `python3 mentor.py`。

不知道该选哪款工具时，保留默认的「从截图判断」，展开 **查看实测操作**，在 **搜索实测记录** 中输入 `PNG 宽度`。页面会在工具名、标题和步骤中查找同时包含这两个词的记录。也可以先选工具再搜；关键词只用于本页筛选，不会发送给模型。

要获得针对自己截图的回复，需要支持图像输入和 Chat Completions 的模型服务。在 PowerShell 中按 Ctrl+C 停止网页，配置后重新启动。默认模型服务根地址是 `https://api.openai.com/v1`。其他兼容服务可通过 `MENTOR_BASE_URL` 指定，例如 `http://127.0.0.1:8000/v1`。服务端会追加 `/chat/completions`。

> **Token 与费用提示**：在截图工作区点击「下一步」才会向所选模型发送当前图片、系统说明、问题和最多 12 条近期文字消息。视觉请求和多轮指导可能消耗较多 token，请按需使用并留意额度与计费。生成工具步骤、记入现场读数、浏览练习和操作内置演示都不调用模型。

```powershell
$env:MENTOR_MODEL = Read-Host '视觉模型名称'
$mentorSecret = Read-Host '模型 API 密钥' -AsSecureString
$env:MENTOR_API_KEY = [System.Net.NetworkCredential]::new('', $mentorSecret).Password
py -3 mentor.py
```

### 连接多个 AI API（可选 Pi AI）

如果希望在同一个本地工作台切换多个视觉模型，可用 `MENTOR_PROFILES` 配置服务端 profile。API 密钥只通过 `secret.api_key_env` 指定环境变量名，不写入 JSON、网页或 Git。页面只显示标签、模型和目标主机；切换已有练习时会先要求新建练习，旧截图和对话不会转发给新模型。

兼容 OpenAI Chat Completions 的网关不需要 Node。下面的配置同时提供一个自定义兼容网关和四种 Pi AI 原生服务商中的一个：

```powershell
$env:LOCAL_VISION_KEY = Read-Host '兼容网关 API 密钥'
$env:OPENAI_API_KEY = Read-Host 'OpenAI API 密钥'
$env:MENTOR_DEFAULT_PROFILE = 'openai-pi'
$env:MENTOR_PROFILES = @'
[
  {"id":"local-gateway","label":"本地兼容网关","provider":"openai-compatible","model":"vision-local","transport":"compatible","base_url":"http://127.0.0.1:8000/v1","secret":{"api_key_env":"LOCAL_VISION_KEY"}},
  {"id":"openai-pi","label":"OpenAI · Pi AI","provider":"openai","model":"gpt-4o-mini","transport":"pi","secret":{"api_key_env":"OPENAI_API_KEY"}}
]
'@
```

Pi AI 桥支持 `openai`、`anthropic`、`google` 和 `openrouter` 的内置视觉模型目录。安装可选依赖后启动：

```powershell
npm ci --prefix pi-bridge --ignore-scripts
py -3 mentor.py
```

需要 Node.js **22.19.0 或更高版本**。示例模型仅代表 Pi 目录中支持图像的模型，不代表你的账号拥有权限或额度；未配置依赖的 profile 会显示为不可用，不会自动改投另一个服务商。Pi 桥只完成一次视觉问答，不注册工具、不运行 Pi Agent、不保存会话，也不跟随 API 重定向。

使用 Windows EXE 时，OpenAI 兼容接口仍无需 Node；只有选择原生 Pi 接口，才要在启动器所在目录运行 `npm ci --prefix .\_internal\pi-bridge --ignore-scripts`。在已配置模型环境变量的 PowerShell 中运行 `.\CTFVisionMentor.exe`，启动器才会继承本次会话的配置。

本工作台借鉴了 [ZeroA](https://github.com/huihuilikaile/ZeroA) 的分区式工作台和模型设置思路；没有复制其 GPL-3.0 源码。实际模型抽象使用 MIT 许可的 [Pi AI](https://github.com/earendil-works/pi/tree/main/packages/ai) 包。

### 工作台预览

下面的画面来自本地合成配置的断网验收，不包含真实模型密钥或用户截图；窄屏布局在 390px 和 320px 宽度下均无横向溢出。

![桌面工作台预览](docs/screenshots/workbench-desktop.png)

![手机窄屏工作台预览](docs/screenshots/workbench-mobile.png)

### 从没有工具步骤的 WP 开始

1. 启动本机导师，在 **从材料到工具步骤 → WP 复现** 中打开[示例 WP](examples/guided-plans/reference.md)，点 **转换为工具步骤**。若手里只有题面，选 **题目解题**，可从[同一张图片的示例题面](examples/guided-plans/challenge.txt)开始。支持粘贴或导入 UTF-8 Markdown/TXT，最多 200,000 字节、100 步；原文中的链接不会被打开。
2. 第一张卡指出要用十六进制查看器确认 PNG 签名和 IHDR，再从偏移 `0x10` 和 `0x14` 读取两个大端整数。**原文预期**中的 `32 × 16` 是作者记载，不代表你已复现。展开卡片可对照原文及行号。
3. 可自己操作工具，也可把[随项目提供的图片](web/practice/files/mentor.png)选入本步演示，点击 **演示这一步** 查看本地读数。核对后点 **记入本步**，再进下一步。若看到不同的值，就记录差异，不必改成参考答案。
4. 想分享复现过程，选 **导出核对记录（Markdown）**：每一步都列出原文出处、工具动作、参考预期和你的实测。想保留整份原文和当前草稿，选 **备份本入口笔记（JSON）**。截图工作区的 **导出 WP** 则保存实际发送过的图片和反馈。需要 AI 帮你读界面时，可从支持的卡片带入问题；仍须自己选择画面并确认发送。

![WP 复现：原文、工具动作与本次 PNG 实测读数](docs/screenshots/wp-reproduction.png)

目前有七类工具步骤：PNG 字段、Base64 文本、文件 SHA-256、文本差异、ZIP 成员列表、离线抓包统计和音频频谱。WP 如果只给出一行 `print(base64.b64decode("TUVOVE9SLU9L").decode("utf-8"))`，也能转换为在 CyberChef 选择 **From Base64**、输入文本、核对输出的步骤，无需运行这段 Python。

其中 PNG 宽高、SHA-256 和 Base64 文本另有浏览器内演示。其余未识别的材料保留为可定位的原文和待确认事项，不会猜测结果或运行导入的命令、脚本。网页内演示不是接管外部工具窗口；Windows 宿主中的单步演示见下文。

### 下次从同一步继续

离开前点 **备份本入口笔记（JSON）**，在下载目录确认文件已保存。下次打开工作台，先选择与备份相同的入口（「题目解题」或「WP 复现」），在 **从备份继续** 选择这个 JSON，再点 **恢复此入口的笔记**。新版会回到导出时正在看的卡片，保留草稿、个人读数和确认状态。若入口已有内容，替换前会询问；不是笔记的 JSON 或无法核对的步骤不会覆盖当前内容。

**以前的笔记也能用。** v0.5.1 的备份不记录当时看的卡片，恢复后会定位到第一个未确认步骤；如果全都确认了，则定位到最后一步。例如恢复这份[真实旧版示例备份](tests/fixtures/v0.5.1-wp-notes.json)，会保留第 1 步的 **32 × 16**，并让你从第 2 步继续。Markdown 是阅读报告，不是可恢复的备份；截图、密钥和导师对话也不从笔记恢复。整个恢复过程不调用模型。

![从旧版备份回到第二步：Base64 结果仍待自己核对](docs/screenshots/resume-notes.png)

## 边操作边看图

- **手动操作**。在工具中打开练习样本，在导师页点「选择工具窗口」并允许浏览器共享该窗口。点「下一步」才会发送当前一帧。按导师提示在工具里操作，再点「下一步」发送新画面。也可上传、粘贴或拖入 PNG、JPEG、WebP 截图，单张最多 6 MiB。
- **自动看图**。载入本地图像后，每点一次「下一步」，模型可以让网页内置查看器做一次居中缩放、RGB 通道切换、最低位显示或重置。画面变化后再点下一步，导师才能解读新画面。此模式需要模型服务支持 `response_format: json_schema`。你也可以直接点查看器按钮调整显示。
- **保留证据**。成功轮次的图片和回复只在本页内存中。先点 **导出 WP**，在下载目录中打开 ZIP，核对无误后再点 **我已确认 ZIP 已保存**。有新轮次时需要重新导出。切换模式或新建练习前，页面会提醒你核对未保存的记录；刷新或关闭时浏览器也可能提示，但这不是自动备份。解压后可编辑 `WP.md`，或打开 `WP.html` 打印成 PDF；`screenshots/` 保存每轮实际发送的图像。

### 让 AI 只看结果区

1. 在 **手动操作** 中选择工具窗口或上传截图，选实际的 **当前工具**，勾选 **只给 AI 看固定区域**。拖选含字段名和读数的面板，也可选快捷区域后微调像素坐标。点 **确认只发送此区域**：选框以外的像素在本地裁掉，不会随请求发送。
2. 填写版本 / 布局名和区域名，确认后点 **记住命名区域**。下次从同一工具、同一源尺寸的模板中选择即可；浏览器或桌面工作台只保存几何信息与名称，不保存模板截图。换来源或尺寸需重新确认，不会自动退回发整窗。同尺寸下若自己移动了停靠面板、改变缩放，也要重新核对。
3. 同一来源和选区连续点 **下一步**，如果本次区域图与上一成功轮完全相同、且没有新问题，就在本地跳过，不请求模型、不新增 WP 记录。可以输入新问题或点 **仍然发送这张选区图**。窗口在桌面上移动、选区外工具栏有变化，无需因此重发整窗。

**用自带示例核对**：上传 [CyberChef 三栏练习图](web/practice/evidence/cyberchef-to-hex.png)，选 **CyberChef**，开启固定区域并把布局名留空，在 **可用区域模板** 中选 **示例 · 三栏布局 / Output 开头**。1260 × 800 的原图只发 626 × 92 就包括整行输出，约为原像素数的 5.71%；**这不是实际 token 或费用的下降比例**。需要核对输入时可切到 **Input 开头**。模板来自该示例布局，并非自动识别软件版本。

**需要同时读两处？** 在手动模式中，先选 **Input 开头**，点 **固定第一块，加入第二个区域**，再选 **Output 开头**。也可以手动框选，或分别套用自己保存的单个区域模板。核对本地拼图的内容和顺序，点 **确认只发送这两块 → 下一步**。这张示例的原图为 1260×800，两块各 626×92；发出的是一张 1256×92 的图，中间是 4 像素的灰色分隔，不包含原本夹在两处之间的画面。任何一块变化都会更新发送的拼图；两块都不变且没有新问题时仍会跳过。选区重叠或拼图不比一个选框省像素时，页面会提示调整而非发送整窗。点 **返回只看第一块** 可回到单区；目前不单独保存组合模板。

网页监听本机回环地址。共享视频在本地预览；点击发送时，模型只收到当轮的一张图、问题、工具名及最多 12 条历史文字消息。局部截图附带区域标注、原尺寸和坐标；WP 收录与本轮发送相同的图片。**未开启裁剪**时，手动上传的图片仍按原文件发送，除画面外也请检查不想分享的图片元数据（如 GPS 定位）。自动看图和独立源码浮窗不使用双区拼图；浏览内置练习不发送图片。

## 在当前 Codex 对话里使用两个按钮

Windows 控件只负责取得一帧并向指定对话排队。**你看一看** 请求导师在原对话解释当前画面，键盘鼠标由你使用。**你来操作** 请求具备桌面操作能力的宿主演示一个本地查看动作，例如展开已选节点或选中一个字段。导师先讲目的，核对当前窗口后演示一步，再在原对话报告屏幕上的结果。

控件需要 Windows、带 Tk 的 Python 3.12、Pillow 11.2.1 或更高版本，以及支持 `codex queue` 的 Codex CLI。把命令中的对话 UUID 和目录替换成自己的值。当前 Codex 宿主需要能读取这个目录。

```powershell
py -3.12 -m pip install "Pillow>=11.2.1"
pyw -3.12 tools/visual_control.pyw --thread "[当前对话UUID]" --session-dir "[本地记录目录]"
```

点击后，在两秒内切回要展示的工具窗口。控件将本轮截图保存到记录目录。「已排队」表示原对话尚待处理该帧；若宿主提示需要恢复，可回到同一对话说「处理控件请求」。也可以直接在支持图片输入的助手中使用项目的教学指令，手动发送工具截图。[教学指令](SKILL.md)

**独立源码浮窗的局部查看**：点 **框选 / 重选…** 并在两秒内切回工具，拖选读数区或输入像素坐标，点 **确认选区**。框选不会排队或保存整图。之后每次点 **你看一看**，记录目录里的 `window.png` 和对话里看到的都是当前区域的新画面；换窗口、进程或尺寸会阻止发送。同尺寸下面板移位请主动重选。浮窗选区仅在本次打开期间有效，不与网页模板共用；局部模式禁用 **你来操作**，取消勾选 **只看固定区域** 才恢复整窗。

## 选择练习

| 想练的操作 | 入口 |
| --- | --- |
| 查看清单、区分发现与实测、定位某款工具的截图 | [工具总表](TOOLS.md) |
| 打开桌面样本、读界面字段、定位文件偏移 | [Windows 原生工具](examples/native-practice/README.md) · [文件查看与反编译](examples/native-viewers/README.md) |
| 阅读网页元素、比较编码转换、在可见终端逐条运行命令 | [浏览器练习](examples/browser-practice/README.md) · [WSL 练习](examples/wsl-practice/README.md) |
| 在编辑器看代码并核对输出 | [编辑器练习](examples/editor-practice/README.md) |
| 在 010 Editor 逐字段核对 PNG 的签名、块类型、宽度和高度 | [PNG 样本与脚本](examples/png/README.md) |

练习包带有样本与实测截图。重做某款工具的界面操作需要本机安装对应程序。可在项目根目录运行 `py -3 inventory/coverage.py` 查看当前统计，或运行 `py -3 inventory/coverage.py --tool "FinalShell"` 查看指定工具的入口、已验证步骤和截图。

### 在 VS Code 逐行写出 PNG 分析代码

在 VS Code 1.85 或更高版本中，打开扩展视图的「…」菜单，选择 **Install from VSIX…**，选中发布页的 `ctf-mentor-workbench-0.1.0.vsix`。也可以从项目根目录运行下面的命令，在独立窗口加载扩展源码。[下载 v0.1.0](https://github.com/pener5577/ctf-vision-mentor/releases/tag/v0.1.0)

```powershell
code --new-window --extensionDevelopmentPath="$PWD/editor-extension"
```

在加载了扩展的窗口按 Ctrl+Shift+P，运行 **CTF 视觉导师：开始逐步演示**。点击「下一步」，扩展会在新建的 Python 编辑器里逐行写入分析代码，同步高亮所读字节。默认步骤在本机运行，支持模型接口的编辑器可另行启用 AI 讲解。也可从命令面板选 **CTF 视觉导师：分析自己的 PNG 文件头**。[扩展定义](editor-extension/package.json)

## 整理自己的 WP

记录打开题目、选择工具、实际读数和验证结果。把参考练习的结果与自己这一轮的截图分开注明。网页导出的 Markdown 可以直接作为初稿。[WP 写作模板](references/wp-template.md)

若已有 Markdown，可先列出将被收录的文件。工具也会递归查看被链接的 Markdown，其引用的本地附件不限于图片。`--list` 每行输出一个包内相对路径，不创建目录或 ZIP。请检查清单里是否有不想分享的文件。

```powershell
py -3 tools/package_wp.py --list "解题记录/WP.md"
py -3 tools/package_wp.py "解题记录/WP.md" "解题记录.zip"
```

第二条命令成功时会替换同名 ZIP；需要留存旧版时请换一个输出文件名。网页的 **导出 WP** 下载当前练习，而这两条命令用于打包你已有的本地 Markdown。

## 维护与验证

在仓库根目录，用 Python 3.9+ 和 Node.js 22+ 运行网页/后端离线测试；安装可选 Pi 依赖后，再用 Node.js 22.19.0+ 运行桥接测试。无需模型密钥或桌面工具。

```powershell
py -3 -m unittest discover -s tests -v
node --test tests/practice.test.js tests/wp-session.test.cjs tests/wp-reproduction.test.cjs tests/plan-demo.test.cjs tests/capture-region.test.cjs
npm test --prefix pi-bridge
```

可选浏览器验收：装有 Python Playwright 和 Chromium 时运行 `py -3 tests/browser_capture_region_smoke.py` 检查实际发送与 WP 的像素，运行 `py -3 tests/browser_crop_repeat_smoke.py` 核对去重、主动重发和失败重试，运行 `py -3 tests/browser_capture_pair_smoke.py` 核对双区顺序、像素和 ZIP。使用系统 Chrome 时可追加 `--browser "Chrome 可执行文件的绝对路径"`。这些测试使用本地模拟接口，不捕获真实桌面、不调用模型。

[Windows 构建与验收](packaging/windows/README.md) · [版本记录](CHANGELOG.md) · [GitHub Releases](https://github.com/pener5577/ctf-vision-mentor/releases)
