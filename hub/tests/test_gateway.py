import asyncio
import base64
import io
import json

import httpx
import pytest
from jarvis_hub.gateway import Gateway
from jarvis_hub.toolproto import CLOSE, OPEN
from openskydive.config import Config
from openskydive.providers.fake import FakeProvider
from PIL import Image

AUTH = {"authorization": "Bearer t"}
TOOLS = [{"type": "function", "function": {"name": "mo", "description": "mở", "parameters": {"type": "object"}}}]


def call(gateway, method, path, **kw):
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(gateway.app()), base_url="http://h") as c:
            return await c.request(method, path, **kw)

    return asyncio.run(go())


@pytest.fixture
def plan(monkeypatch):
    made = []

    def use(script):
        def make(spec, config):
            made.append(FakeProvider(script=script, chunk=3))
            return made[-1]

        monkeypatch.setattr("jarvis_hub.gateway.get_provider", make)
        return made

    return use


def chat(g, **body):
    body = {"model": "claudecode:sonnet", "messages": [{"role": "user", "content": "chào"}], **body}
    return call(g, "POST", "/v1/chat/completions", json=body, headers=AUTH)


def test_token_is_required():
    g = Gateway("t", Config())
    assert call(g, "GET", "/health").json() == {"ok": True}
    for headers in ({}, {"authorization": "Bearer sai"}, {"authorization": "t"}):
        for path in ("/providers", "/v1/models"):
            assert call(g, "GET", path, headers=headers).status_code == 401


def test_plan_reply_and_tool_call(plan):
    plan("xin chào")
    r = chat(Gateway("t", Config())).json()
    assert r["choices"][0]["message"] == {"role": "assistant", "content": "xin chào"}
    plan(OPEN + '{"name":"mo","arguments":{"x":1}}' + CLOSE)
    r = chat(Gateway("t", Config()), tools=TOOLS).json()["choices"][0]
    assert r["finish_reason"] == "tool_calls" and r["message"]["tool_calls"][0]["function"]["name"] == "mo"


def test_plan_stream_is_openai_sse(plan):
    plan("được " + OPEN + '{"name":"mo","arguments":{}}' + CLOSE)
    r = chat(Gateway("t", Config()), tools=TOOLS, stream=True)
    lines = [x[6:] for x in r.text.splitlines() if x.startswith("data: ")]
    assert lines[-1] == "[DONE]"
    deltas = [json.loads(x)["choices"][0] for x in lines[:-1]]
    assert "".join(d["delta"].get("content", "") for d in deltas) == "được "
    assert deltas[-2]["delta"]["tool_calls"][0]["index"] == 0 and deltas[-1]["finish_reason"] == "tool_calls"


def test_images_reach_the_plan_as_frames(plan):
    made = plan("ok")
    out = io.BytesIO()
    Image.new("RGBA", (2000, 1000)).save(out, "PNG")
    url = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()
    content = [{"type": "text", "text": "xem"}, {"type": "image_url", "image_url": {"url": url}}]
    assert chat(Gateway("t", Config()), messages=[{"role": "user", "content": content}]).status_code == 200
    assert made[0].calls[0]["images"] == 1


@pytest.mark.parametrize(
    "body",
    [
        {"model": 1},
        {"messages": []},
        {"messages": ["x"]},
        {"model": "la:x"},
        {"model": "openai:"},
        {"model": "claudecode:--dangerously-skip-permissions"},
        {"messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "http://10.0.0.1/a"}}]}]},
    ],
)
def test_bad_requests(body):
    assert chat(Gateway("t", Config()), **body).status_code == 400


def test_api_vendor_is_forwarded_with_its_own_key(monkeypatch):
    seen = []

    def upstream(request):
        seen.append(request)
        return httpx.Response(200, json={"ok": 1})

    monkeypatch.setenv("GEMINI_API_KEY", "khoa-that")
    http = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
    r = chat(Gateway("t", Config(), http), model="gemini:gemini-x", tools=TOOLS)
    assert r.json() == {"ok": 1}
    assert str(seen[0].url).endswith("/v1beta/openai/chat/completions")
    assert seen[0].headers["authorization"] == "Bearer khoa-that"
    body = json.loads(seen[0].content)
    assert body["model"] == "gemini-x" and body["tools"] == TOOLS


def test_port_8000_is_only_probed_when_configured(monkeypatch):
    seen = []
    http = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: seen.append(r.url.port) or httpx.Response(200)))
    call(Gateway("t", Config(), http), "GET", "/providers", headers=AUTH)
    assert 11434 in seen and 8000 not in seen
    monkeypatch.setenv("OPENSKYDIVE_VLLM_BASE_URL", "http://localhost:8123/v1")
    http = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: seen.append(r.url.port) or httpx.Response(200)))
    rows = call(Gateway("t", Config(), http), "GET", "/providers", headers=AUTH).json()
    rows = rows if isinstance(rows, list) else rows["providers"]
    assert 8123 in seen and next(r for r in rows if r["id"] == "vllm:")["ready"]


def test_missing_key_and_upstream_error(monkeypatch):
    http = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(429, text="chậm lại")))
    assert chat(Gateway("t", Config(), http), model="openai:x").status_code == 401
    monkeypatch.setenv("OPENAI_API_KEY", "sk-khoa-rat-bi-mat-0123456789")
    r = chat(Gateway("t", Config(), http), model="openai:x")
    assert r.status_code == 429 and "chậm lại" in r.text and "bi-mat" not in r.text


def test_local_models_never_go_through_a_proxy(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.invalid:8080")
    g = Gateway("t", Config())
    assert not g._client("ollama").trust_env and g._client("openai").trust_env
