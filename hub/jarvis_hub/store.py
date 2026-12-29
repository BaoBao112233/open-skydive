"""Thư mục dữ liệu chung, ghi file nguyên tử và kho khóa mã hóa DPAPI."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path
from typing import Any


def home() -> Path:
    override = os.environ.get("JARVIS_ONE_HOME")
    base = Path(override) if override else Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JarvisOne"
    base.mkdir(parents=True, exist_ok=True)
    return base


def write_atomic(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        for wait in (0.02, 0.05, 0.1, 0.3, None):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:  # tiến trình khác đang đọc file
                if wait is None:
                    raise
                time.sleep(wait)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def dpapi(data: bytes, protect: bool) -> bytes:
    """Mã hóa hoặc giải mã theo tài khoản Windows hiện tại."""
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    buf = ctypes.create_string_buffer(data, len(data))
    source, out = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), _Blob()
    call = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    if not call(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(out)):
        raise OSError("Windows không mã hóa hoặc giải mã được dữ liệu của tài khoản này")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        kernel32.LocalFree(ctypes.cast(out.data, ctypes.c_void_p))


@contextmanager
def _exclusive(path: Path) -> Iterator[None]:
    """Một tiến trình tại một thời điểm: app, MCP và CLI dùng chung các file này."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    for f in (kernel32.WaitForSingleObject, kernel32.ReleaseMutex, kernel32.CloseHandle):
        f.argtypes = [wintypes.HANDLE, wintypes.DWORD][: 2 if f is kernel32.WaitForSingleObject else 1]
    name = hashlib.sha256(str(path.resolve()).casefold().encode()).hexdigest()[:24]
    handle = kernel32.CreateMutexW(None, False, f"Local\\JarvisOne-{name}")
    try:
        if kernel32.WaitForSingleObject(handle, 5000) not in (0, 0x80):  # 0x80: chủ cũ đã chết
            raise OSError(f"{path.name} đang bị tiến trình khác giữ")
        try:
            yield
        finally:
            kernel32.ReleaseMutex(handle)
    finally:
        kernel32.CloseHandle(handle)


class SecretJson:
    """Một file JSON mã hóa DPAPI."""

    def __init__(self, name: str):
        self.path = home() / name

    def _read(self) -> dict:
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return {}
        try:
            value = json.loads(dpapi(raw, False))
        except (OSError, ValueError) as exc:
            raise ValueError(f"{self.path.name} hỏng hoặc của tài khoản khác") from exc
        return value if isinstance(value, dict) else {}

    def load(self) -> dict:
        """Để đọc: không đọc được thì coi là rỗng."""
        try:
            return self._read()
        except (OSError, ValueError):
            return {}

    def update(self, change: Callable[[dict], Any]) -> None:
        """Đọc, sửa, ghi. Không đọc được thì báo lỗi, không ghi đè dữ liệu đang có."""
        with _exclusive(self.path):
            try:
                data = self._read()
            except ValueError:
                os.replace(self.path, self.path.with_suffix(".bad"))
                data = {}
            change(data)
            write_atomic(self.path, dpapi(json.dumps(data, ensure_ascii=False).encode(), True))


def export_keys(config) -> None:
    """Đưa khóa đã lưu vào môi trường của tiến trình này; biến đã có được ưu tiên."""
    for vendor, value in SecretJson("keys.bin").load().items():
        names = config.key_envs.get(vendor)
        if names and not config.has_api_key(vendor):
            os.environ[names[0]] = value
