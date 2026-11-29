# Pi 单轮视觉桥

这是本地导师的可选 Node 子进程，不是 Pi CLI、桌面助手或常驻服务。使用 [Pi AI SDK](https://github.com/earendil-works/pi/tree/main/packages/ai) 的静态目录和 `completeSimple`；只装依赖不会自动启用，也不会启动图像请求。服务端配置见[项目 README](../README.md)。

在仓库根目录安装（Node.js **22.19.0 及以上**）：

```sh
npm ci --prefix pi-bridge --ignore-scripts
npm test --prefix pi-bridge
```

| 服务商 ID | 内置目录中的视觉模型示例 | 对应示例的线上接口 |
| --- | --- | --- |
| `openai` | `gpt-4o-mini` | OpenAI Responses |
| `anthropic` | `claude-sonnet-4-5` | Anthropic Messages |
| `google` | `gemini-2.5-flash` | Google Gemini generateContent 流 |
| `openrouter` | `openai/gpt-4o-mini` | OpenRouter Chat Completions |

这些示例通过锁定版本的离线目录检查，并不代表你的账号一定拥有模型权限。仅允许选定服务商目录中标记为支持图像的聊天模型，不进行在线发现、自动更换服务商或降级为纯文字模型。

**调用边界**：父进程用 UTF-8 stdin 传入一次 `{provider,model,apiKey,messages,actions}`，读取 stdout 的 `{reply}` 或 `{error}`。不要把密钥放入命令行或测试。消息由系统说明、最多 12 条历史文字和本轮一张 PNG/JPEG/WebP 截图组成；无工具注册、无自动重试、无会话文件、不跟随 HTTP 重定向。调用只发往所选服务商的 HTTPS 源。自动看图只请求文本 JSON，查看器是否应用动作仍由父进程校验。

**验证范围**：测试使用真实 SDK 序列化本轮请求，并用进程内模拟的四种原生响应验证解码，不使用真实账号或外部模型，也不产生推理费用。
