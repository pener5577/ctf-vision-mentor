# CTF 视觉导师

你拿鼠标，导师看截图。它帮你在 IDA、x64dbg、Stegsolve、010 Editor、WinHex、Yakit、FinalShell、Burp Suite 等工具里找到一个值得观察的细节，说明下一步手动操作和判断依据，然后等你反馈。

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

## 截图与隐私

网页仅监听本机回环地址。选择图片时只在浏览器预览；点击提问才会将当前截图、工具名称、问题和最近最多 12 条文字消息发往配置的模型服务。之前的截图不会作为历史附件重发。本地应用把练习保存在当前页面内存，刷新页面或开始新练习会清空页面记录。模型服务端如何处理已发送内容取决于服务商。发送前可裁去终端密钥、请求令牌等无关内容。
