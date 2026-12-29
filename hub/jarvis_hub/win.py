"""Win32 cho các làn chạy nền: liệt kê cửa sổ, gửi thông điệp, chụp cửa sổ.

Chuột và phím được gửi bằng PostMessage tới đúng cửa sổ đích. Con trỏ thật và
focus bàn phím của người dùng không bị động tới.
"""

from __future__ import annotations

import ctypes
import os
import time
from ctypes import wintypes
from dataclasses import dataclass

from openskydive._win32 import ensure_dpi_aware

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")

HWND, LPARAM, WPARAM = wintypes.HWND, ctypes.c_ssize_t, ctypes.c_size_t
_SIGS = {
    user32: {
        "PostMessageW": (wintypes.BOOL, [HWND, wintypes.UINT, WPARAM, LPARAM]),
        "GetWindowThreadProcessId": (wintypes.DWORD, [HWND, ctypes.POINTER(wintypes.DWORD)]),
        "IsWindow": (wintypes.BOOL, [HWND]),
        "IsWindowVisible": (wintypes.BOOL, [HWND]),
        "IsIconic": (wintypes.BOOL, [HWND]),
        "GetAncestor": (HWND, [HWND, wintypes.UINT]),
        "GetForegroundWindow": (HWND, []),
        "GetWindowLongW": (wintypes.LONG, [HWND, ctypes.c_int]),
        "SetForegroundWindow": (wintypes.BOOL, [HWND]),
        "mouse_event": (None, [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, WPARAM]),
        "SendMessageTimeoutW": (
            LPARAM,
            [HWND, wintypes.UINT, WPARAM, LPARAM, wintypes.UINT, wintypes.UINT, ctypes.POINTER(WPARAM)],
        ),
        "GetWindowTextW": (ctypes.c_int, [HWND, wintypes.LPWSTR, ctypes.c_int]),
        "GetClassNameW": (ctypes.c_int, [HWND, wintypes.LPWSTR, ctypes.c_int]),
        "GetWindowRect": (wintypes.BOOL, [HWND, ctypes.POINTER(wintypes.RECT)]),
        "ScreenToClient": (wintypes.BOOL, [HWND, ctypes.POINTER(wintypes.POINT)]),
        "ChildWindowFromPointEx": (HWND, [HWND, wintypes.POINT, wintypes.UINT]),
        "MapVirtualKeyW": (wintypes.UINT, [wintypes.UINT, wintypes.UINT]),
        "GetDC": (wintypes.HDC, [HWND]),
        "ReleaseDC": (ctypes.c_int, [HWND, wintypes.HDC]),
        "PrintWindow": (wintypes.BOOL, [HWND, wintypes.HDC, wintypes.UINT]),
        "GetAsyncKeyState": (ctypes.c_short, [ctypes.c_int]),
    },
    kernel32: {
        "OpenProcess": (wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]),
        "CloseHandle": (wintypes.BOOL, [wintypes.HANDLE]),
        "QueryFullProcessImageNameW": (
            wintypes.BOOL,
            [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)],
        ),
    },
    gdi32: {
        "CreateCompatibleDC": (wintypes.HDC, [wintypes.HDC]),
        "CreateCompatibleBitmap": (wintypes.HBITMAP, [wintypes.HDC, ctypes.c_int, ctypes.c_int]),
        "SelectObject": (wintypes.HGDIOBJ, [wintypes.HDC, wintypes.HGDIOBJ]),
        "DeleteObject": (wintypes.BOOL, [wintypes.HGDIOBJ]),
        "DeleteDC": (wintypes.BOOL, [wintypes.HDC]),
        "GetDIBits": (
            ctypes.c_int,
            [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT],
        ),
    },
}
for _lib, _functions in _SIGS.items():
    for _name, (_res, _args) in _functions.items():
        getattr(_lib, _name).restype = _res
        getattr(_lib, _name).argtypes = _args

WM_KEYDOWN, WM_KEYUP, WM_CHAR, WM_MOUSEMOVE, WM_MOUSEWHEEL, WM_MOUSEHWHEEL = 0x100, 0x101, 0x102, 0x200, 0x20A, 0x20E
_BUTTONS = {"left": (0x201, 0x202, 1), "right": (0x204, 0x205, 2), "middle": (0x207, 0x208, 0x10)}
VK = {
    "return": 0x0D, "enter": 0x0D, "tab": 0x09, "escape": 0x1B, "esc": 0x1B, "space": 0x20, "delete": 0x08,
    "backspace": 0x08, "forwarddelete": 0x2E, "del": 0x2E, "home": 0x24, "end": 0x23, "pageup": 0x21,
    "pagedown": 0x22, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}  # fmt: skip
_EXTENDED = {0x2E, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28}


ASK_TITLE = "Jarvis cần bạn xác nhận"
OVERLAY_TITLE = "Jarvis overlay"
_OWN = {ASK_TITLE, OVERLAY_TITLE}  # không làn nào, kể cả của tiến trình hub khác, được chạm vào


class LaneError(RuntimeError):
    """Lỗi có thể đưa nguyên văn cho người dùng và cho model."""


@dataclass(frozen=True)
class Window:
    hwnd: int
    pid: int
    title: str
    exe: str
    cls: str


def exe_name(pid: int) -> str:
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        ok = kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
        return os.path.basename(buf.value).lower() if ok else ""
    finally:
        kernel32.CloseHandle(handle)


def pid_of(hwnd: int) -> int:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def describe(hwnd: int) -> Window:
    title, cls = ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(128)
    user32.GetWindowTextW(hwnd, title, 300)
    user32.GetClassNameW(hwnd, cls, 128)
    pid = pid_of(hwnd)
    return Window(int(hwnd), pid, title.value, exe_name(pid), cls.value)


def windows() -> list[Window]:
    """Cửa sổ chính có tiêu đề và đang hiện, theo thứ tự từ trên xuống."""
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        cloaked = wintypes.DWORD()
        dwmapi.DwmGetWindowAttribute(HWND(hwnd), 14, ctypes.byref(cloaked), 4)
        if user32.IsWindowVisible(hwnd) and not cloaked.value:
            found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    me = os.getpid()
    out = [describe(h) for h in found]
    return [w for w in out if w.title and w.title not in _OWN and w.pid != me and w.cls not in ("Progman", "Shell_TrayWnd")]


def find_window(query: str | int) -> Window:
    """Theo hwnd, tên tiến trình hoặc một phần tiêu đề. Nhập nhằng thì báo lỗi, không đoán."""
    if isinstance(query, int) or str(query).isdigit():
        hwnd = int(query)
        if not user32.IsWindow(hwnd) or user32.GetAncestor(hwnd, 2) != hwnd:
            raise LaneError(f"cửa sổ {hwnd} không còn tồn tại")
        found = describe(hwnd)
        if found.title in _OWN or found.pid == os.getpid():
            raise LaneError("đây là cửa sổ của chính Jarvis")
        return found
    q = str(query).strip().casefold()
    if not q:
        raise LaneError("cần tên cửa sổ")
    every = windows()
    tests = (
        lambda w: w.title.casefold() == q,
        lambda w: w.exe in (q, q + ".exe"),
        lambda w: q in w.title.casefold(),
    )
    for test in tests:
        hits = [w for w in every if test(w)]
        if len(hits) == 1:
            return hits[0]
        if hits:
            listing = "; ".join(f"{w.hwnd} {w.title[:40]!r}" for w in hits[:6])
            raise LaneError(f"nhiều cửa sổ khớp {query!r}, hãy dùng số hwnd: {listing}")
    raise LaneError(f"không thấy cửa sổ {query!r}")


def rect(hwnd: int) -> tuple[int, int, int, int]:
    r = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        raise LaneError("cửa sổ đã đóng")
    return r.left, r.top, r.right, r.bottom


def post(hwnd: int, msg: int, wparam: int, lparam: int) -> None:
    if not user32.PostMessageW(hwnd, msg, wparam, lparam):
        if ctypes.get_last_error() == 5:
            raise LaneError("ứng dụng đích chạy quyền quản trị nên Windows chặn thao tác")
        raise LaneError("cửa sổ đích không nhận thao tác")


def _pack(x: int, y: int) -> int:
    return ctypes.c_int32(((y & 0xFFFF) << 16) | (x & 0xFFFF)).value


def _to_client(hwnd: int, x: int, y: int) -> tuple[int, int]:
    p = wintypes.POINT(x, y)
    user32.ScreenToClient(hwnd, ctypes.byref(p))
    return p.x, p.y


def child_at(root: int, x: int, y: int) -> int:
    """Cửa sổ con sâu nhất tại điểm màn hình, chỉ trong `root`, kể cả khi `root` bị che."""
    left, top, right, bottom = rect(root)
    if not (left <= x < right and top <= y < bottom):
        raise LaneError("điểm bấm nằm ngoài cửa sổ của làn")
    current = root
    for _ in range(32):
        child = user32.ChildWindowFromPointEx(current, wintypes.POINT(*_to_client(current, x, y)), 1 | 2)
        if not child or child == current:
            return current
        current = child
    return current


def settle(extra: float = 0.0) -> None:
    """Thông điệp post nằm trong hàng đợi, còn lời gọi UIA tới sau lại được xử lý trước. Nhường một nhịp."""
    time.sleep(0.03 + extra)


def click(root: int, x: int, y: int, button: str = "left", count: int = 1) -> None:
    click_child(child_at(root, x, y), x, y, button, count)


def click_child(target: int, x: int, y: int, button: str = "left", count: int = 1) -> None:
    point = _pack(*_to_client(target, x, y))
    down, up, held = _BUTTONS[button]
    post(target, WM_MOUSEMOVE, 0, point)
    for i in range(count):
        # Lần bấm thứ hai là thông điệp double-click (down + 2), như Windows vẫn gửi.
        post(target, down + 2 if i % 2 else down, held, point)
        post(target, up, 0, point)
    settle()


def press_button(button: int) -> None:
    """Bấm nút Win32 bằng đúng một thông điệp, nên không thể đứt giữa nhấn và nhả."""
    post(button, 0xF5, 0, 0)  # BM_CLICK
    settle()


def scroll(root: int, x: int, y: int, notches: int, horizontal: bool = False) -> None:
    """notches > 0 là cuộn xuống hoặc sang phải."""
    delta = max(-32760, min(32760, notches * 120 * (1 if horizontal else -1)))
    msg = WM_MOUSEHWHEEL if horizontal else WM_MOUSEWHEEL
    post(child_at(root, x, y), msg, (delta & 0xFFFF) << 16, _pack(x, y))
    settle()


class _GuiThread(ctypes.Structure):
    _fields_ = (
        [("size", wintypes.DWORD), ("flags", wintypes.DWORD)]
        + [(n, HWND) for n in ("active", "focus", "capture", "menu", "move", "caret")]
        + [("rect", wintypes.RECT)]
    )


def key_target(root: int) -> int:
    info = _GuiThread()
    info.size = ctypes.sizeof(info)
    thread = user32.GetWindowThreadProcessId(root, None)
    if user32.GetGUIThreadInfo(thread, ctypes.byref(info)):
        for hwnd in (info.focus, info.caret):
            if hwnd and user32.GetAncestor(hwnd, 2) == root:
                return hwnd
    return root


def press(root: int, keys: list[str], target: int | None = None) -> None:
    if len(keys) != 1:
        raise LaneError("phím tắt tổ hợp không chạy nền được; hãy bấm nút hoặc menu tương ứng")
    vk = VK.get(keys[0].lower())
    if vk is None:
        raise LaneError(f"phím {keys[0]!r} không hỗ trợ khi chạy nền")
    hwnd = target or key_target(root)
    base = 1 | (user32.MapVirtualKeyW(vk, 0) << 16) | ((1 << 24) if vk in _EXTENDED else 0)
    post(hwnd, WM_KEYDOWN, vk, base)
    post(hwnd, WM_KEYUP, vk, ctypes.c_int32(base | (3 << 30)).value)
    settle()


def type_text(root: int, text: str, target: int | None = None) -> None:
    hwnd = target or key_target(root)
    data = text.replace("\n", "\r").encode("utf-16-le")
    for i in range(0, len(data), 2):
        post(hwnd, WM_CHAR, int.from_bytes(data[i : i + 2], "little"), 1)
        if i % 256 == 254:
            time.sleep(0.005)  # hàng đợi thông điệp có giới hạn
    settle(len(text) * 0.0002)


def class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, buf, 128)
    return buf.value


def takes_key(hwnd: int, key: str) -> bool:
    """Phím chỉ thêm chữ vào ô này. Enter trong ô một dòng thì bấm nút mặc định của hộp thoại."""
    if "edit" not in class_name(hwnd).lower():
        return False
    return key == "space" or bool(user32.GetWindowLongW(hwnd, -16) & 0x4)  # ES_MULTILINE


def replace_text(edit: int, text: str) -> None:
    """Thay toàn bộ chữ của một ô Edit/RichEdit mà không cần focus."""
    data = ctypes.create_unicode_buffer(text.replace("\r\n", "\n").replace("\n", "\r\n"))
    for msg, w, l in ((0xB1, 0, -1), (0xC2, 1, ctypes.addressof(data))):  # EM_SETSEL, EM_REPLACESEL
        if not user32.SendMessageTimeoutW(edit, msg, w, l, 2, 3000, ctypes.byref(WPARAM())):
            raise LaneError("ô nhập không trả lời")


def user_switching() -> bool:
    """Người dùng đang bấm chuột, Alt-Tab hoặc phím Windows: mọi đổi cửa sổ là do họ."""
    return any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x01, 0x02, 0x04, 0x12, 0x5B, 0x5C))


def bring_back(hwnd: int) -> None:
    """Đưa cửa sổ người dùng đang dùng về trước, sau khi một cửa sổ nền tự nhảy lên."""
    # Windows chỉ nghe tiến trình vừa có thao tác nhập. Một sự kiện chuột rỗng, không
    # di chuyển và không bấm, là đủ.
    user32.mouse_event(0, 0, 0, 0, 0)
    user32.SetForegroundWindow(hwnd)


class _BitmapInfo(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG), ("planes", wintypes.WORD),
        ("bits", wintypes.WORD), ("compression", wintypes.DWORD), ("image", wintypes.DWORD), ("xppm", wintypes.LONG),
        ("yppm", wintypes.LONG), ("used", wintypes.DWORD), ("important", wintypes.DWORD), ("colors", wintypes.DWORD * 3),
    ]  # fmt: skip


def capture(hwnd: int):
    """Ảnh PIL của riêng cửa sổ, kể cả khi bị che. Cửa sổ thu nhỏ thì không chụp được."""
    from PIL import Image

    if user32.IsIconic(hwnd):
        raise LaneError("cửa sổ đang thu nhỏ nên không chụp được")
    left, top, right, bottom = rect(hwnd)
    w, h = right - left, bottom - top
    if w <= 0 or h <= 0 or w * h > 40_000_000:
        raise LaneError("kích thước cửa sổ không hợp lệ")
    screen = user32.GetDC(None)
    dc = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, w, h)
    old = gdi32.SelectObject(dc, bitmap)
    try:
        if not user32.PrintWindow(hwnd, dc, 2):  # PW_RENDERFULLCONTENT
            raise LaneError("ứng dụng không cho chụp cửa sổ")
        info = _BitmapInfo(ctypes.sizeof(_BitmapInfo) - 12, w, -h, 1, 32)
        buf = ctypes.create_string_buffer(w * h * 4)
        gdi32.SelectObject(dc, old)
        if gdi32.GetDIBits(dc, bitmap, 0, h, buf, ctypes.byref(info), 0) != h:
            raise LaneError("không đọc được ảnh cửa sổ")
        return Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).copy()
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(dc)
        user32.ReleaseDC(None, screen)


ensure_dpi_aware()
