"""Gửi lệnh tới pet qua kênh loopback (docs/CONTRACT.md)."""

from __future__ import annotations

import json
import socket

from . import store


def call(op: str, timeout: float = 2.0, **args) -> dict:
    info = store.read_json(store.home() / "pet.json")
    if not isinstance(info, dict):
        return {"ok": False, "error": "pet chưa chạy"}
    try:
        with socket.create_connection(("127.0.0.1", int(info["port"])), timeout) as conn:
            conn.sendall(json.dumps({**args, "token": info["token"], "op": op}).encode() + b"\n")
            with conn.makefile("rb") as reader:
                reply = json.loads(reader.readline(65536))
    except (OSError, ValueError, KeyError, TypeError):
        return {"ok": False, "error": "pet không trả lời"}
    return reply if isinstance(reply, dict) else {"ok": False, "error": "pet trả lời sai định dạng"}
