"""Macro tự học: việc đã làm xong bằng model thì lần sau chạy lại không cần model.

Bước được lưu theo vai trò, tên và automation id của phần tử, không theo tọa độ
hay số #N. File được mã hóa DPAPI vì có thể chứa chữ người dùng đã gõ.
"""

from __future__ import annotations

import contextlib
import hashlib
import threading
import time

from . import intents
from .store import SecretJson

MAX_MACROS = 500


def key(exe: str, cls: str, instruction: str) -> str:
    text = "\0".join((exe, cls, intents.normalize(instruction).casefold()))
    return hashlib.sha256(text.encode()).hexdigest()[:32]


class Macros:
    def __init__(self) -> None:
        self.file = SecretJson("macros.bin")
        self.lock = threading.Lock()

    def get(self, k: str) -> list[dict] | None:
        with self.lock:
            entry = self.file.load().get(k)
        return entry["steps"] if entry else None

    # Lưu macro hỏng chỉ mất một lần tăng tốc. Không được để nó biến một việc đã làm
    # xong thành "thất bại", vì bên gọi sẽ làm lại lần nữa.
    def put(self, k: str, steps: list[dict]) -> None:
        def change(data: dict) -> None:
            data[k] = {"steps": steps, "t": time.time()}
            for old in sorted(data, key=lambda i: data[i]["t"])[:-MAX_MACROS]:
                del data[old]

        self._update(change)

    def drop(self, k: str) -> None:
        self._update(lambda data: data.pop(k, None))

    def _update(self, change) -> None:
        with self.lock, contextlib.suppress(OSError):
            self.file.update(change)
