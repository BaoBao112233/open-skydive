"""Loopback JSON-line control channel (see docs/CONTRACT.md).

Network threads only parse and authenticate; every operation runs on the Tk
thread, which drains the queue with `pump()`.
"""

from __future__ import annotations

import hmac
import json
import os
import queue
import secrets
import socket
import threading
from pathlib import Path
from typing import Any, Dict, List, Mapping, Protocol, Tuple

from i18n import LANGS

MAX_LINE = 64 * 1024
MAX_SAY = 500
MAX_CLIENTS = 8
STATES = ("idle", "listening", "thinking", "working", "done", "error")
APPEARANCE_RANGES: Dict[str, Tuple[int, int]] = {
    "height": (48, 400), "hue": (0, 359), "saturation": (0, 200), "opacity": (20, 100),
}
MAX_NAME = 32

Request = Dict[str, Any]
Response = Dict[str, Any]


class PetTarget(Protocol):
    """What the control channel needs from the pet application."""

    def set_state(self, value: str) -> None: ...
    def say(self, text: str) -> None: ...
    def list_skins(self) -> Tuple[List[Dict[str, Any]], str]: ...
    def set_skin(self, skin_id: str) -> bool: ...
    def skin_preview(self, skin_id: str) -> str: ...
    def import_skin_path(self, source: str) -> str: ...
    def delete_user_skin(self, skin_id: str) -> bool: ...
    def set_appearance(self, changes: Dict[str, Any]) -> Dict[str, Any]: ...
    def set_language(self, value: str) -> None: ...
    def request_quit(self) -> None: ...


def validate_appearance(request: Mapping[str, Any]) -> Dict[str, Any]:
    """Extract appearance changes, raising ValueError on bad input."""
    changes: Dict[str, Any] = {}
    for key, (lo, hi) in APPEARANCE_RANGES.items():
        if key not in request:
            continue
        value = request[key]
        if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
            raise ValueError(f"{key} must be an integer in {lo}..{hi}")
        changes[key] = value
    if "name" in request:
        name = request["name"]
        if not isinstance(name, str) or not 0 < len(name.strip()) <= MAX_NAME:
            raise ValueError(f"name must be 1..{MAX_NAME} characters")
        changes["name"] = name.strip()
    return changes


def _string(request: Mapping[str, Any], key: str) -> str:
    value = request.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{key} must be a non-empty string")
    return value


def _choice(request: Mapping[str, Any], choices: Tuple[str, ...]) -> str:
    value = _string(request, "value")
    if value not in choices:
        raise ValueError(f"value must be one of {', '.join(choices)}")
    return value


def _say(target: PetTarget, request: Request) -> Response:
    text = _string(request, "text")
    if len(text) > MAX_SAY:
        raise ValueError(f"text is longer than {MAX_SAY} characters")
    target.say(text)
    return {}


def _skins(target: PetTarget, _request: Request) -> Response:
    skins, active = target.list_skins()
    return {"skins": skins, "active": active}


def _set_skin(target: PetTarget, request: Request) -> Response:
    if not target.set_skin(_string(request, "id")):
        raise ValueError("unknown skin id")
    return {}


def _delete_skin(target: PetTarget, request: Request) -> Response:
    if not target.delete_user_skin(_string(request, "id")):
        raise ValueError("only imported skins can be deleted")
    return {}


_OPS = {
    "ping": lambda t, r: {},
    "state": lambda t, r: t.set_state(_choice(r, STATES)) or {},
    "say": _say,
    "skins": _skins,
    "set_skin": _set_skin,
    "preview": lambda t, r: {"image": t.skin_preview(_string(r, "id"))},
    "import_skin": lambda t, r: {"id": t.import_skin_path(_string(r, "path"))},
    "delete_skin": _delete_skin,
    "appearance": lambda t, r: dict(t.set_appearance(validate_appearance(r))),
    "language": lambda t, r: t.set_language(_choice(r, LANGS)) or {},
    "quit": lambda t, r: t.request_quit() or {},
}


def execute(target: PetTarget, request: Request) -> Response:
    """Run one authenticated request against the pet (Tk thread)."""
    op = request.get("op")
    handler = _OPS.get(op) if isinstance(op, str) else None
    if handler is None:
        return {"ok": False, "error": "unknown op"}
    try:
        return {"ok": True, **handler(target, request)}
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:  # a failing op must not kill the UI loop
        return {"ok": False, "error": f"internal error: {type(exc).__name__}"}


class ControlServer:
    """TCP server on 127.0.0.1 with a random port and token stored in pet.json."""

    def __init__(self, target: PetTarget, data_dir: Path, timeout: float = 5.0) -> None:
        self.target = target
        self.path = Path(data_dir) / "pet.json"
        self.timeout = timeout
        self.token = secrets.token_urlsafe(32)
        self.port = 0
        self._queue: queue.Queue = queue.Queue(maxsize=64)
        self._slots = threading.Semaphore(MAX_CLIENTS)
        self._sock: socket.socket | None = None

    def start(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 0))
        sock.listen(MAX_CLIENTS)
        self._sock = sock
        self.port = sock.getsockname()[1]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"port": self.port, "token": self.token}), encoding="utf-8")
        os.replace(tmp, self.path)
        threading.Thread(target=self._accept, args=(sock,), daemon=True).start()

    def stop(self) -> None:
        if self._sock is not None:
            self._sock.close()
            self._sock = None
        try:
            if json.loads(self.path.read_text(encoding="utf-8")).get("token") == self.token:
                self.path.unlink()
        except (OSError, ValueError, AttributeError):
            pass

    def pump(self, limit: int = 16) -> None:
        """Execute queued requests; call from the Tk thread."""
        for _ in range(limit):
            try:
                request, reply = self._queue.get_nowait()
            except queue.Empty:
                return
            reply.put(execute(self.target, request))

    def _accept(self, sock: socket.socket) -> None:
        while True:
            try:
                conn, _addr = sock.accept()
            except OSError:
                return
            if not self._slots.acquire(blocking=False):
                conn.close()
                continue
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        try:
            with conn:
                conn.settimeout(self.timeout)
                response = self._respond(conn)
                conn.sendall(json.dumps(response, ensure_ascii=False).encode("utf-8") + b"\n")
                conn.shutdown(socket.SHUT_WR)
                while conn.recv(MAX_LINE):  # drain so the reply is not lost to a reset
                    pass
        except OSError:
            pass
        finally:
            self._slots.release()

    def _read_line(self, conn: socket.socket) -> bytes:
        buf = bytearray()
        while b"\n" not in buf:
            if len(buf) > MAX_LINE:
                raise ValueError("line too long")
            chunk = conn.recv(4096)
            if not chunk:
                break
            buf += chunk
        line = bytes(buf.split(b"\n", 1)[0])
        if len(line) > MAX_LINE:
            raise ValueError("line too long")
        return line

    def _respond(self, conn: socket.socket) -> Response:
        try:
            request = json.loads(self._read_line(conn).decode("utf-8"))
        except ValueError as exc:
            too_long = str(exc) == "line too long"
            return {"ok": False, "error": "line too long" if too_long else "invalid JSON"}
        except RecursionError:
            return {"ok": False, "error": "invalid JSON"}
        token = request.get("token") if isinstance(request, dict) else None
        if not isinstance(token, str) or not hmac.compare_digest(
            token.encode("utf-8", "surrogatepass"), self.token.encode("ascii")
        ):
            return {"ok": False, "error": "unauthorized"}
        return self._dispatch(request)

    def _dispatch(self, request: Request) -> Response:
        reply: queue.Queue = queue.Queue(maxsize=1)
        try:
            self._queue.put_nowait((request, reply))
            return reply.get(timeout=self.timeout)
        except (queue.Full, queue.Empty):
            return {"ok": False, "error": "pet is busy"}
