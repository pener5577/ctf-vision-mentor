# CTF 视觉导师

你拿鼠标，导师看截图。它帮你在 IDA、x64dbg、Stegsolve、010 Editor、WinHex、Yakit、FinalShell、Burp Suite 等工具里找到一个值得观察的细节，说明下一步手动操作和判断依据，然后等你反馈。

## 取得解题 WP

在能操作桌面和生成文件的对话中，导师边实操边留存关键窗口截图与读数。题目解完后，在同一条对话里提供图文 PDF 和可编辑包。每个判断都能追溯到当时的原图、源码或实际输出，结尾说明最终结果如何核验。[查看 WP 写作模板](references/wp-template.md)

使用本地网页时，点 **「导出 WP」** 下载当前练习的 ZIP。它包含各成功轮次实际发送的截图、导师回复、可编辑的 `WP.md` 和排版好的 `WP.html`。先解压，再打开 HTML 并打印为 PDF。刷新页面或开始新练习前，先导出要保留的记录。处理还在进行时导出的记录可用于复盘；解题结束后可在 Markdown 中补上最终答案和验证情况。

已有自己的 `WP.md` 时，将插图和原图放在文档所在目录或其子目录内，用相对路径引用。在项目根目录执行以下命令，打包器会把正文以及链接到的本地材料一起装入 ZIP。

```powershell
python tools/package_wp.py "解题记录/WP.md" "解题记录.zip"
```

## 直接在视觉助手里使用

把 [SKILL.md](SKILL.md) 作为支持图片输入的助手的自定义指令，或作为文本附件发给助手并请它按这份说明教学。再附上当前工具截图，说说你想看懂什么。

例如，你在 010 Editor 中打开了一份图片练习附件，可以连同截图问「我想确认文件格式，第一眼应该看哪里？」如果截图里能辨认出偏移列，导师可能提示「请从偏移 0 开始选中前 8 个字节，看看字符区对应了哪些可读字符」。操作后再发选区截图或回复读数。

## 在 Windows 运行本地网页

准备 Python 3.9 或更高版本，以及支持图片输入、兼容 Chat Completions 的模型服务。应用只用 Python 标准库。在项目目录打开 PowerShell，执行以下命令。模型名请填写服务商提供的实际标识。

```powershell
$env:MENTOR_MODEL = Read-Host '视觉模型名称'
$mentorSecret = Read-Host '模型 API 密钥' -AsSecureString
$env:MENTOR_API_KEY = [System.Net.NetworkCredential]::new('', $mentorSecret).Password
py -3 mentor.py
```

默认模型服务根地址为 `https://api.openai.com/v1`。如使用其他服务，在启动前设置 `$env:MENTOR_BASE_URL`，例如本机服务可以填 `http://127.0.0.1:8000/v1`。应用会自动追加 `/chat/completions`。如果系统用 `python` 启动 Python 3，可用 `python mentor.py`。更改配置后重启服务。

打开[本机导师页面](http://127.0.0.1:8765)，选择、粘贴或拖入一张 PNG、JPEG 或 WebP 截图（最大 6 MiB），写下问题，点击「请导师指点下一步」。操作后用新截图继续提问；同一张截图也可以继续追问。回到 PowerShell 按 Ctrl+C 可停止服务。

展开「当前工具」下的 **查看实测操作**，可逐步对照练习文件、操作目的和当时的界面读数。有过程图的步骤附有「查看这一步」，练习末尾可以打开结果图。保留「从截图判断」能浏览全部记录，选定具体工具后只显示该工具的练习。已登记的工具在手动问答中也会提供对应的操作参考。[实测记录](web/practice/verified.json)

要在有界面的浏览器中逐步重现这些操作，可使用项目配套的[浏览器练习回放](examples/browser-practice/README.md)。

7-Zip、TweakPNG、Wireshark、CTF-NetA、ReHex、JADX GUI 和 010 Editor 设有[Windows 原生练习入口](examples/native-practice/README.md)。打开固定样本后，按步骤在程序窗口中核对读数。练习卡附有当时的窗口截图。

## 截图与隐私

网页仅监听本机回环地址。选择图片时只在浏览器预览；点击提问才会将当前截图、工具名称、问题和最近最多 12 条文字消息发往配置的模型服务。之前的截图不会作为历史附件重发。本地应用把练习保存在当前页面内存，刷新页面或开始新练习会清空页面记录。模型服务端如何处理已发送内容取决于服务商。发送前可裁去终端密钥、请求令牌等无关内容。
