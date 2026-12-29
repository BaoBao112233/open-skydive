"""Máy chủ MCP của hub. Ít công cụ và mô tả ngắn, vì schema được gửi lại mỗi lượt."""

from __future__ import annotations

import asyncio
import os
import threading
from contextlib import asynccontextmanager
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

from . import pet as pet_client
from . import store, win
from .lanes import Engine, Task


class LaneTask(BaseModel):
    do: str
    window: str | None = None


def default_provider() -> str:
    return os.environ.get("JARVIS_LANE_PROVIDER") or (store.read_json(store.home() / "config.json") or {}).get(
        "lane_provider", ""
    )


def build(engine: Engine | None = None) -> FastMCP:
    box: dict[str, Engine] = {"engine": engine} if engine else {}

    lock = threading.Lock()

    def get() -> Engine:
        with lock:  # hai lời gọi đầu tiên cùng lúc không được tạo hai Engine
            if "engine" not in box:
                box["engine"] = Engine()
            return box["engine"]

    @asynccontextmanager
    async def lifespan(_):
        try:
            yield {}
        finally:
            if "engine" in box:
                box["engine"].close()

    server = FastMCP("jarvis-hub", lifespan=lifespan)

    @server.tool()
    async def windows() -> list[str]:
        """List open windows as `hwnd exe title`."""
        return [f"{w.hwnd} {w.exe} {w.title[:80]}" for w in await asyncio.to_thread(win.windows)]

    @server.tool()
    async def look(window: str) -> dict[str, Any]:
        """Read a window's controls as text (cheaper than a screenshot)."""
        return await asyncio.to_thread(lambda: get().look(window))

    @server.tool()
    async def read(window: str, limit: int = 20000) -> str:
        """Read all text and links of a window's page, including parts not scrolled to."""
        return await asyncio.to_thread(lambda: get().read(window, limit))

    @server.tool()
    async def run_parallel(tasks: list[LaneTask], provider: str = "", dry_run: bool = False) -> list[dict]:
        """Do 1-8 tasks at once, one cursor per window, in the background; the user's mouse stays free.
        `window`: hwnd, exe or title; omit it when `do` starts by opening an app. `do`: the whole task in the user's words."""
        jobs = [Task(t.do, t.window) for t in tasks]
        spec = provider or default_provider()
        await asyncio.to_thread(pet_client.call, "state", 0.5, value="working")
        results: list = []
        try:
            results = await asyncio.to_thread(lambda: get().run(jobs, spec, dry_run=dry_run))
        finally:
            ok = bool(results) and all(r.ok for r in results)
            await asyncio.to_thread(pet_client.call, "state", 0.5, value="done" if ok else "error")
        return [r.compact() for r in results]

    @server.tool()
    async def stop() -> str:
        """Stop every cursor now."""
        get().stop_event.set()
        return "stopped"

    @server.tool()
    async def pet(
        op: Literal["say", "state", "skins", "set_skin", "appearance", "language"], args: dict[str, Any] | None = None
    ) -> dict:
        """Control the desktop pet. say{text} state{value} set_skin{id} language{value}
        appearance{height,hue 0-359,saturation 0-200,opacity 20-100,name}"""
        clean = {k: v for k, v in (args or {}).items() if k not in ("token", "op", "timeout")}
        return await asyncio.to_thread(lambda: pet_client.call(op, **clean))

    return server
