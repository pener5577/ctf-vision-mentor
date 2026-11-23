"""本机截图导师服务，使用 Python 3.9+ 标准库。"""

import argparse
import base64
import binascii
import json
import os
import re
import socket
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
MAX_IMAGE = 6 * 1024 * 1024
MAX_BODY = MAX_IMAGE * 4 // 3 + 384 * 1024
MAX_RESPONSE = 1024 * 1024
HOST = "127.0.0.1"
STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".png": "image/png",
    ".woff2": "font/woff2",
}


class InputError(ValueError):
    """输入内容无法作为一次截图问答处理。"""


class ProviderError(Exception):
    """只向浏览器展示不含凭据及题目内容的服务提示。"""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def endpoint_url():
    base = os.environ.get("MENTOR_BASE_URL", "https://api.openai.com/v1").strip()
    try:
        parts = urlsplit(base)
        parts.port  # 触发端口格式检查
    except ValueError as exc:
        raise ValueError("请检查 MENTOR_BASE_URL 的地址和端口。") from exc
    local_http = parts.scheme == "http" and parts.hostname in {"localhost", HOST, "::1"}
    if (not parts.hostname or parts.username is not None or parts.password is not None
            or parts.query or parts.fragment or (parts.scheme != "https" and not local_http)):
        raise ValueError("MENTOR_BASE_URL 需要是 HTTPS 地址，或本机 HTTP 地址，例如 http://127.0.0.1:8000/v1。")
    return base.rstrip("/") + "/chat/completions"


def text_field(value, name, limit):
    if not isinstance(value, str) or len(value) > limit:
        raise InputError(f"{name}应为不超过 {limit} 个字符的文字。")
    return value.strip()


def image_field(value):
    if not isinstance(value, str):
        raise InputError("请先选择一张截图。")
    header, sep, content = value.partition(",")
    types = {"data:image/png;base64", "data:image/jpeg;base64", "data:image/webp;base64"}
    if header not in types or not sep or not content:
        raise InputError("支持 PNG、JPEG 或 WebP 截图。")
    if len(content) > MAX_IMAGE * 4 // 3:
        raise InputError("截图大小超过 6 MiB，请裁剪或缩小后再试。")
    try:
        raw = base64.b64decode(content, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise InputError("截图编码不完整，请重新选择图片。") from exc
    signatures = {
        "data:image/png;base64": raw.startswith(b"\x89PNG\r\n\x1a\n"),
        "data:image/jpeg;base64": raw.startswith(b"\xff\xd8\xff"),
        "data:image/webp;base64": raw.startswith(b"RIFF") and raw[8:12] == b"WEBP",
    }
    if not signatures[header]:
        raise InputError("截图内容与声明的图片格式不一致，请重新导出图片。")
    return value


def messages_for(payload, instructions):
    if not isinstance(payload, dict):
        raise InputError("问答请求应为 JSON 对象。")
    screenshot = image_field(payload.get("image"))
    tool = text_field(payload.get("tool", ""), "工具名称", 100)
    question = text_field(payload.get("question", ""), "问题", 2400)
    history = payload.get("history", [])
    if not isinstance(history, list) or len(history) > 12:
        raise InputError("请仅附上最近 12 条对话消息。")
    messages = [{"role": "system", "content": instructions}]
    for item in history:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            raise InputError("历史消息应包含用户或导师的文字。")
        content = text_field(item.get("content"), "历史消息", 6000)
        if content:
            messages.append({"role": item["role"], "content": content})
    prompt = question or "请从我当前的截图指出一个适合手动学习的下一步。"
    if tool:
        prompt = f"我标注的工具：{tool}\n{prompt}"
    messages.append({"role": "user", "content": [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": screenshot}},
    ]})
    return messages


def coach(messages, config):
    api_url, api_key, model = config
    payload = json.dumps({"model": model, "messages": messages})
    headers = {"Content-Type": "application/json", "Authorization": "Bearer " + api_key}
    request = Request(api_url, data=payload.encode("utf-8"), headers=headers, method="POST")
    handlers = [NoRedirect()]
    if urlsplit(api_url).hostname in {"localhost", HOST, "::1"}:
        handlers.append(ProxyHandler({}))
    try:
        # 防止将当前截图或密钥随模型服务重定向转发到另一目的地。
        with build_opener(*handlers).open(request, timeout=75) as response:
            raw = response.read(MAX_RESPONSE + 1)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise ProviderError("模型服务拒绝了请求，请检查 API 密钥与模型权限。") from exc
        if exc.code == 429:
            raise ProviderError("模型服务暂时限流或额度不足，请稍后重试并检查额度。") from exc
        raise ProviderError(f"模型服务返回 HTTP {exc.code}，请检查接口地址及模型的图像输入支持。") from exc
    except (URLError, OSError, ValueError) as exc:
        raise ProviderError("未能连接模型服务，请检查接口地址、网络或超时情况。") from exc
    if len(raw) > MAX_RESPONSE:
        raise ProviderError("模型回复过长，请重新尝试。")
    try:
        result = json.loads(raw)
        reply = result["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("empty reply")
        return reply.strip()
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        raise ProviderError("模型服务没有返回可显示的文字，请检查 Chat Completions 兼容性。") from exc


class MentorHandler(BaseHTTPRequestHandler):
    server_version = "CTFVisionMentor/1.0"

    def log_request(self, code="-", size="-"):
        # 不将本地请求、问题或截图记录到日志。
        pass

    def respond(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json_response(self, status, data):
        self.respond(status, json.dumps(data).encode("utf-8"),
                     "application/json; charset=utf-8")

    def local_request(self):
        port = self.server.server_port
        host_header = self.headers.get("Host", "")
        allowed = {f"{HOST}:{port}", f"localhost:{port}"}
        if port == 80:
            allowed.update({HOST, "localhost"})
        origin = self.headers.get("Origin")
        if host_header not in allowed or (origin and origin != "http://" + host_header):
            self.json_response(HTTPStatus.FORBIDDEN, {"error": "仅接受本机页面的请求。"})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        path = self.path.partition("?")[0]
        if path == "/api/status":
            _, key, model = self.server.model_config
            self.json_response(HTTPStatus.OK, {"configured": bool(key and model), "model": model})
            return
        name = "index.html" if path == "/" else path.removeprefix("/")
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9]+", name):
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "页面不存在。"})
            return
        file = WEB / name
        content_type = STATIC_TYPES.get(file.suffix)
        if not content_type or not file.is_file():
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "页面不存在。"})
            return
        self.respond(HTTPStatus.OK, file.read_bytes(), content_type)

    def do_POST(self):
        if not self.local_request():
            return
        if self.path != "/api/coach":
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "接口不存在。"})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_response(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "请求应使用 application/json。"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= MAX_BODY:
            self.json_response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "请求大小无效，请使用 6 MiB 以内的截图。"})
            return
        try:
            self.connection.settimeout(90)
            payload = json.loads(self.rfile.read(size))
            messages = messages_for(payload, self.server.instructions)
        except InputError as exc:
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        except (ValueError, RecursionError, socket.timeout):
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": "未能读取 JSON 请求。"})
            return
        _, key, model = self.server.model_config
        if not key or not model:
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "请配置 MENTOR_API_KEY 和 MENTOR_MODEL 后重启服务。"})
            return
        try:
            reply = coach(messages, self.server.model_config)
        except ProviderError as exc:
            self.json_response(HTTPStatus.BAD_GATEWAY, {"error": str(exc)})
            return
        self.json_response(HTTPStatus.OK, {"reply": reply})


def main():
    parser = argparse.ArgumentParser(description="启动 CTF 视觉导师本地页面")
    parser.add_argument("--port", type=int, default=8765, help="本地端口（默认 8765）")
    args = parser.parse_args()
    try:
        api_url = endpoint_url()
        instructions = (ROOT / "SKILL.md").read_text(encoding="utf-8-sig")
        guide = ROOT / "references" / "tool-guide.md"
        if guide.is_file():
            instructions += "\n\n" + guide.read_text(encoding="utf-8-sig")
        server = ThreadingHTTPServer((HOST, args.port), MentorHandler)
    except (OSError, ValueError, OverflowError) as exc:
        parser.exit(1, f"启动失败：{exc}\n")
    server.instructions = instructions
    server.model_config = (api_url, os.environ.get("MENTOR_API_KEY", "").strip(),
                           os.environ.get("MENTOR_MODEL", "").strip())
    with server:
        print(f"CTF 视觉导师已启动：http://{HOST}:{server.server_port}  （Ctrl+C 结束）", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
