"""Gateway tương thích OpenAI trên loopback.

- API key và máy chủ local: chuyển thẳng tới endpoint chat/completions của nhà
  cung cấp, nên giữ nguyên tool calling và prompt cache của họ.
- Gói ChatGPT, Claude: chạy CLI chính thức mà người dùng đã đăng nhập, qua
  provider của brain. Không đọc hay sao chép thông tin đăng nhập.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hmac
import io
import json
import os
import re
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

import httpx
from openskydive.config import DEFAULT_BASE_URLS, Config, load_config, split_spec
from openskydive.providers import get_provider
from openskydive.redact import redact
from openskydive.types import Frame, Message
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route

from . import store, toolproto

DEFAULT_PORT = 8799
MAX_BODY = 32 * 1024 * 1024
MAX_IMAGE = 12 * 1024 * 1024
KEEP_IMAGES = 2  # ảnh cũ hơn là phần tốn token nhất mà ít giá trị nhất

# Đường dẫn chat/completions chuẩn OpenAI, tính từ base_url của brain.
CHAT_PATH = {"gemini": "/openai/chat/completions"}
LABELS = {
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "gemini": "Google Gemini",
    "openrouter": "OpenRouter",
    "deepseek": "DeepSeek",
    "vercel": "Vercel AI Gateway",
    "ollama": "Ollama",
    "lmstudio": "LM Studio",
    "vllm": "vLLM",
    "openai-compatible": "Máy chủ tương thích OpenAI",
}
API = ("openai", "anthropic", "gemini", "openrouter", "deepseek", "vercel")
LOCAL = ("ollama", "lmstudio", "vllm", "openai-compatible")
PLANS = {"chatgpt": "chatgpt", "codex": "chatgpt", "claudecode": "claudecode", "claude-code": "claudecode"}
_MODEL = re.compile(r"[A-Za-z0-9][\w./:@+-]{0,127}")


MAX_SYSTEM = 12_000


class BadRequest(ValueError):
    pass


def _frame(url: str) -> Frame:
    from PIL import Image

    head, sep, data = url.partition(";base64,")
    if not sep or not head.startswith("data:image/"):
        raise BadRequest("chỉ nhận ảnh dạng data:image/...;base64")
    try:
        raw = base64.b64decode(data, validate=True)
        if len(raw) > MAX_IMAGE:
            raise BadRequest("ảnh quá lớn")
        with Image.open(io.BytesIO(raw)) as im:
            if im.width * im.height > 50_000_000:
                raise BadRequest("ảnh quá lớn")
            im = im.convert("RGB")
            im.thumbnail((1280, 1280))
            out = io.BytesIO()
            im.save(out, "JPEG", quality=75)
            return Frame(out.getvalue(), im.width, im.height, time.monotonic())
    except (binascii.Error, OSError) as exc:
        raise BadRequest("không đọc được ảnh") from exc


def _is_image(part: Any) -> bool:
    return isinstance(part, dict) and part.get("type") == "image_url"


def drop_old_images(messages: list[dict]) -> list[dict]:
    """Chỉ giữ KEEP_IMAGES ảnh mới nhất; ảnh cũ thành một dòng chú thích."""
    left, out = KEEP_IMAGES, []
    for m in reversed(messages):
        content = m.get("content")
        if isinstance(content, list) and any(map(_is_image, content)):
            parts = []
            for part in reversed(content):
                if _is_image(part):
                    left -= 1
                    if left < 0:
                        part = {"type": "text", "text": "[ảnh cũ đã lược]"}
                parts.append(part)
            m = {**m, "content": parts[::-1]}
        out.append(m)
    return out[::-1]


def to_plan_messages(messages: list[dict], tools: list[dict]) -> tuple[list[Message], list[Frame]]:
    """Lịch sử OpenAI -> một system và một user, vì CLI nhận một lượt duy nhất."""
    system, turns, frames = [], [], []
    for m in messages:
        content, role = m.get("content"), m.get("role")
        if isinstance(content, list):
            texts = []
            for part in content:
                if _is_image(part):
                    frames.append(_frame(str((part.get("image_url") or {}).get("url", ""))))
                    texts.append(f"[ảnh {len(frames)}]")
                elif isinstance(part, dict) and part.get("type") == "text":
                    texts.append(str(part.get("text", "")))
            content = "\n".join(texts)
        content = content if isinstance(content, str) else ""
        if role in ("system", "developer"):
            system.append(content)
        elif role == "assistant":
            for call in m.get("tool_calls") or []:
                fn = call.get("function") or {}
                content += f'\n{toolproto.OPEN}{{"name":"{fn.get("name")}","arguments":{fn.get("arguments") or "{}"}}}{toolproto.CLOSE}'
            turns.append(("Assistant", content.strip()))
        elif role == "tool":
            turns.append(("Tool result", json.dumps(content, ensure_ascii=False)))  # không giả được một lượt User
        else:
            turns.append(("User", content))
    if tools:
        system.append(toolproto.instructions(tools))
    if len(turns) == 1:
        body = turns[0][1]
    else:
        body = "\n\n".join(f"{who}: {text}" for who, text in turns) + "\n\nWrite the next Assistant message only."
    head = "\n\n".join(s for s in system if s)
    if len(head) > MAX_SYSTEM:  # CLI nhận system qua dòng lệnh, Windows giới hạn khoảng 32.000 ký tự
        head, extra = head[:MAX_SYSTEM], head[MAX_SYSTEM:]
        body = f"[System instructions, continued]\n{extra}\n[End of system instructions]\n\n{body}"
    out = [Message("system", head)] if head else []
    return [*out, Message("user", body)], frames


def _chunk(cid: str, model: str, delta: dict, finish: str | None = None, usage: dict | None = None) -> bytes:
    data = {
        "id": cid,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    if usage:
        data["usage"] = usage
    return b"data: " + json.dumps(data, ensure_ascii=False).encode() + b"\n\n"


def _error(message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": {"message": redact(message)[:500], "type": "jarvis_hub"}}, status)


class Gateway:
    def __init__(self, token: str, config: Config | None = None, http: httpx.AsyncClient | None = None):
        self.token = token
        self.config = config or load_config()
        self.http = http or httpx.AsyncClient(timeout=httpx.Timeout(120, connect=8), follow_redirects=False)
        # Proxy của hệ thống không được thấy nội dung gửi tới model trên máy này.
        self.local_http = http or httpx.AsyncClient(timeout=self.http.timeout, follow_redirects=False, trust_env=False)
        self.plans: dict[str, Any] = {}
        self._status: tuple[float, list[dict]] | None = None

    # ---- nhà cung cấp ----
    def _client(self, vendor: str) -> httpx.AsyncClient:
        host = httpx.URL(self.config.base_url(vendor)).host
        return self.local_http if host in ("localhost", "127.0.0.1", "::1") else self.http

    def _unset(self, vendor: str) -> bool:
        """Cổng 8000 mặc định là cổng chung của rất nhiều phần mềm, nên không tự dò.

        Đã gặp máy có luật portproxy chuyển 8000 về chính nó: một lần dò làm cạn cổng TCP
        của cả máy trong vài phút.
        """
        return vendor in ("vllm", "openai-compatible") and self.config.base_url(vendor) == DEFAULT_BASE_URLS[vendor]

    async def _reachable(self, vendor: str) -> bool:
        if self._unset(vendor):
            return False
        try:
            r = await self._client(vendor).get(self.config.base_url(vendor) + "/models", timeout=0.6)
            return r.status_code < 500
        except (httpx.HTTPError, ValueError):
            return False

    async def providers(self) -> list[dict]:
        if self._status and time.monotonic() - self._status[0] < 15:
            return self._status[1]
        from openskydive.providers import chatgpt, claude_code

        claude, codex = await asyncio.gather(
            asyncio.to_thread(claude_code.find_claude), asyncio.to_thread(chatgpt.find_codex)
        )
        out = [
            {
                "id": "chatgpt:",
                "label": "Gói ChatGPT (Codex CLI)",
                "kind": "plan",
                "ready": bool(codex),
                "hint": "Chạy `codex login` nếu chưa đăng nhập." if codex else "Cài Codex CLI rồi chạy `codex login`.",
            },
            {
                "id": "claudecode:",
                "label": "Gói Claude (Claude Code CLI)",
                "kind": "plan",
                "ready": bool(claude),
                "hint": "Chạy `claude auth login` nếu chưa đăng nhập."
                if claude
                else "Cài Claude Code rồi chạy `claude auth login`.",
            },
        ]
        for v in API:
            ready = self.config.has_api_key(v)
            hint = "Thêm tên model sau dấu hai chấm." if ready else f"Lưu khóa: jarvis-hub keys set {v}"
            out.append({"id": f"{v}:", "label": LABELS[v], "kind": "api", "ready": ready, "hint": hint})
        for v, up in zip(LOCAL, await asyncio.gather(*map(self._reachable, LOCAL))):
            if self._unset(v):
                hint = f"Đặt địa chỉ máy chủ trong biến OPENSKYDIVE_{v.upper().replace('-', '_')}_BASE_URL."
            else:
                hint = "Đang chạy." if up else f"Chưa thấy máy chủ tại {self.config.base_url(v)}."
            out.append({"id": f"{v}:", "label": LABELS[v], "kind": "local", "ready": up, "hint": hint})
        self._status = (time.monotonic(), out)
        return out

    # ---- chat ----
    async def chat(self, body: dict) -> Response:
        spec, messages = body.get("model"), body.get("messages")
        if not isinstance(spec, str) or not isinstance(messages, list) or not messages:
            raise BadRequest("cần model và messages")
        if not all(isinstance(m, dict) for m in messages):
            raise BadRequest("messages phải là danh sách object")
        vendor, model = split_spec(spec)
        if model and not _MODEL.fullmatch(model):
            raise BadRequest("tên model không hợp lệ")
        messages = drop_old_images(messages)
        if vendor in PLANS or vendor == "fake":
            return await self._plan(spec, body, messages)
        if vendor not in API + LOCAL:
            raise BadRequest(f"không biết nhà cung cấp {vendor!r}")
        if not model:
            raise BadRequest(f"cần tên model, ví dụ {vendor}:<model>")
        return await self._forward(vendor, {**body, "model": model, "messages": messages})

    async def _forward(self, vendor: str, body: dict) -> Response:
        key = self.config.api_key(vendor)
        if vendor in API and not key:
            return _error(f"chưa có khóa cho {vendor}; chạy: jarvis-hub keys set {vendor}", 401)
        headers = {"authorization": f"Bearer {key}"} if key else {}
        url = self.config.base_url(vendor) + CHAT_PATH.get(vendor, "/chat/completions")
        http = self._client(vendor)
        request = http.build_request("POST", url, json=body, headers=headers)
        upstream = await http.send(request, stream=True)
        if upstream.status_code >= 400 or not body.get("stream"):
            data = await upstream.aread()
            await upstream.aclose()
            if upstream.status_code >= 400:
                return _error(
                    f"{vendor} trả lỗi {upstream.status_code}: {data.decode('utf-8', 'replace')}", upstream.status_code
                )
            return Response(data, 200, media_type="application/json")

        async def pipe() -> AsyncIterator[bytes]:
            try:
                async for part in upstream.aiter_bytes():
                    yield part
            finally:
                await upstream.aclose()

        return StreamingResponse(pipe(), media_type="text/event-stream")

    async def _plan(self, spec: str, body: dict, messages: list[dict]) -> Response:
        tools = [t for t in body.get("tools") or [] if isinstance(t, dict) and t.get("function")]
        if body.get("tool_choice") == "none":
            tools = []
        names = {t["function"].get("name") for t in tools}
        prompt, frames = await asyncio.to_thread(to_plan_messages, messages, tools)
        # Mỗi request một provider: `timing` nằm trên đối tượng, dùng chung sẽ lẫn số liệu.
        provider = get_provider(spec, self.config)
        cid = "chatcmpl-" + uuid.uuid4().hex[:24]
        source = provider.stream(prompt, images=frames, max_tokens=int(body.get("max_tokens") or 4096))

        def usage() -> dict:
            i, o = provider.timing.input_tokens or 0, provider.timing.output_tokens or 0
            return {"prompt_tokens": i, "completion_tokens": o, "total_tokens": i + o}

        if not body.get("stream"):
            text = "".join([part async for part in source])
            text, calls = toolproto.parse_calls(text, names) if names else (text.strip(), [])
            message: dict[str, Any] = {"role": "assistant", "content": text or None}
            if calls:
                message["tool_calls"] = calls
            finish = "tool_calls" if calls else "stop"
            return JSONResponse(
                {
                    "id": cid,
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": spec,
                    "choices": [{"index": 0, "message": message, "finish_reason": finish}],
                    "usage": usage(),
                }
            )

        # Chờ mẩu đầu tiên trước khi trả 200, để lỗi đăng nhập thành mã lỗi HTTP thật.
        first = await anext(source, None)

        async def events() -> AsyncIterator[bytes]:
            held = toolproto.TextStream()
            try:
                yield _chunk(cid, spec, {"role": "assistant", "content": ""})

                async def parts():
                    if first is not None:
                        yield first
                    async for part in source:
                        yield part

                async for part in parts():
                    out = held.feed(part) if names else part
                    if out:
                        yield _chunk(cid, spec, {"content": out})
                rest, calls = toolproto.parse_calls(held.held, names) if held.held else ("", [])
                if rest:
                    yield _chunk(cid, spec, {"content": rest})
                if calls:
                    yield _chunk(cid, spec, {"tool_calls": [{"index": i, **c} for i, c in enumerate(calls)]})
                yield _chunk(cid, spec, {}, "tool_calls" if calls else "stop", usage())
                yield b"data: [DONE]\n\n"
            except Exception as exc:
                yield b"data: " + json.dumps({"error": {"message": redact(str(exc))[:500]}}).encode() + b"\n\n"
            finally:
                await source.aclose()

        return StreamingResponse(events(), media_type="text/event-stream")

    # ---- HTTP ----
    def app(self) -> Starlette:
        expected = ("Bearer " + self.token).encode()

        def guarded(handler):
            async def run(request: Request) -> Response:
                given = request.headers.get("authorization", "").encode()
                if not hmac.compare_digest(given, expected):
                    return _error("sai hoặc thiếu token của hub", 401)
                try:
                    return await handler(request)
                except BadRequest as exc:
                    return _error(str(exc), 400)
                except Exception as exc:
                    return _error(str(exc) or type(exc).__name__, 502)

            return run

        async def health(_: Request) -> Response:
            return JSONResponse({"ok": True})

        async def providers(_: Request) -> Response:
            return JSONResponse(await self.providers())

        async def models(_: Request) -> Response:
            data = [{"id": p["id"], "object": "model", "owned_by": p["kind"]} for p in await self.providers() if p["ready"]]
            return JSONResponse({"object": "list", "data": data})

        async def chat(request: Request) -> Response:
            raw = bytearray()
            async for part in request.stream():
                raw += part
                if len(raw) > MAX_BODY:
                    raise BadRequest("request quá lớn")
            try:
                body = json.loads(raw)
            except ValueError as exc:
                raise BadRequest("body không phải JSON") from exc
            if not isinstance(body, dict):
                raise BadRequest("body phải là object")
            return await self.chat(body)

        @asynccontextmanager
        async def lifespan(_):
            yield
            await self.http.aclose()
            await self.local_http.aclose()

        return Starlette(
            routes=[
                Route("/health", health),
                Route("/providers", guarded(providers)),
                Route("/v1/models", guarded(models)),
                Route("/v1/chat/completions", guarded(chat), methods=["POST"]),
            ],
            lifespan=lifespan,
        )


def serve(port: int = DEFAULT_PORT) -> None:
    import socket

    import uvicorn

    config = load_config()
    store.export_keys(config)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name == "nt":  # không cho tiến trình khác chiếm chung cổng
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        sock.bind(("127.0.0.1", port))
    except OSError as exc:
        raise SystemExit(f"cổng {port} đang được dùng; có thể hub đã chạy") from exc
    token = secrets.token_urlsafe(32)
    path = store.home() / "hub.json"
    info = {"url": f"http://127.0.0.1:{sock.getsockname()[1]}", "token": token, "pid": os.getpid()}
    store.write_atomic(path, json.dumps(info).encode())
    print(f"Jarvis hub: {info['url']}", flush=True)
    try:
        uvicorn.Server(uvicorn.Config(Gateway(token, config).app(), log_level="warning")).run(sockets=[sock])
    finally:
        if (store.read_json(path) or {}).get("pid") == os.getpid():
            path.unlink(missing_ok=True)
