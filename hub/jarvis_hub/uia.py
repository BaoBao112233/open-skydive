"""Đọc và thao tác phần tử qua Windows UI Automation.

Một lần gọi có cache lấy cả cây, thay vì hỏi từng thuộc tính của từng phần tử.
Mỗi đối tượng `Tree` thuộc về đúng một luồng (COM), và mỗi làn có một luồng.
"""

from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes

import comtypes
import comtypes.client

from . import win
from .win import LaneError

_ROLES = {
    50000: "Button", 50002: "CheckBox", 50003: "ComboBox", 50004: "TextField", 50005: "Link", 50007: "Cell",
    50011: "MenuItem", 50013: "RadioButton", 50015: "Slider", 50016: "Incrementor", 50019: "Tab", 50020: "Text",
    50024: "Row", 50029: "Cell", 50030: "TextArea", 50031: "MenuButton",
}  # fmt: skip
ACTIONABLE = set(_ROLES.values()) - {"Text"}
_NAME, _TYPE, _ID, _RECT, _ENABLED, _PASSWORD, _HWND = 30005, 30003, 30011, 30001, 30010, 30019, 30020
_INVOKE, _VALUE, _TOGGLE, _SELECT, _EXPAND = 10000, 10002, 10015, 10010, 10005
_VALUE_TEXT, _IS_SELECTED = 30045, 30079
_CONTENT = {"TextField", "TextArea", "ComboBox", "Cell"}
MAX_ELEMENTS = 150


def _module():
    return comtypes.client.GetModule("UIAutomationCore.dll")


def _create(lib):
    return comtypes.CoCreateInstance(
        comtypes.GUID("{e22ad333-b25f-460c-83d0-0581107395c9}"),  # CUIAutomation8
        interface=lib.IUIAutomation2,
        clsctx=comtypes.CLSCTX_INPROC_SERVER,
    )


def clean(value) -> str:
    text = value if isinstance(value, str) else ""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:200]


class Tree:
    """Bảng phần tử của một cửa sổ. Số #N giữ nguyên khi phần tử vẫn là chính nó."""

    def __init__(self, hwnd: int):
        self.hwnd = hwnd
        self.lib = _module()
        self.uia = _create(self.lib)
        # Ứng dụng treo không được làm treo cả làn.
        self.uia.ConnectionTimeout = 2000
        self.uia.TransactionTimeout = 3000
        self.request = self.uia.CreateCacheRequest()
        for prop in (_NAME, _TYPE, _ID, _RECT, _ENABLED, _PASSWORD, _HWND, _VALUE_TEXT):
            self.request.AddProperty(prop)
        for pattern in (_INVOKE, _VALUE, _TOGGLE, _SELECT, _EXPAND):
            self.request.AddPattern(pattern)
        onscreen = self.uia.CreatePropertyCondition(30022, False)  # IsOffscreen
        self.condition = self.uia.CreateAndCondition(self.uia.ControlViewCondition, onscreen)
        self.table = str(hwnd)
        self.elements: dict[int, dict] = {}
        self._raw: dict[int, object] = {}
        self._ids: dict[tuple, int] = {}

    def get(self, n: int) -> dict | None:
        return self.elements.get(n)

    def refresh(self) -> dict[int, dict]:
        if not win.user32.IsWindow(self.hwnd):
            raise LaneError("cửa sổ của làn đã đóng")
        try:
            root = self.uia.ElementFromHandle(wintypes.HWND(self.hwnd))
            found = root.FindAllBuildCache(4, self.condition, self.request)  # TreeScope_Descendants
        except comtypes.COMError as exc:
            raise LaneError("ứng dụng không trả lời UI Automation") from exc
        rows, seen = [], {}
        for i in range(found.Length):
            try:
                raw = found.GetElement(i)
                role = _ROLES.get(raw.CachedControlType)
            except comtypes.COMError:  # trang đang tải: phần tử vừa biến mất
                continue
            if role is None:
                continue
            r = raw.CachedBoundingRectangle
            if r.right <= r.left or r.bottom <= r.top:
                continue
            name, aid = clean(raw.CachedName), clean(raw.CachedAutomationId)
            if role == "Text" and not name:
                continue
            el = {"role": "AX" + role, "x": r.left, "y": r.top, "w": r.right - r.left, "h": r.bottom - r.top}
            if name:
                el["title"] = name
            if aid and not aid.isdigit():
                el["id"] = aid
            if not raw.CachedIsEnabled:
                el["enabled"] = False
            if raw.CachedIsPassword:
                el["password"] = True
            elif role in _CONTENT:
                text = clean(raw.GetCachedPropertyValue(_VALUE_TEXT))
                if text:
                    el["value"] = text
            key = (role, name if role != "TextArea" else "", aid, raw.CachedNativeWindowHandle)
            seen[key] = seen.get(key, 0) + 1
            rows.append(((*key, seen[key]), el, raw))
        # Ô nhập và ô bảng đi trước, rồi tới phần tử bấm được: thanh công cụ dài (Excel, Word)
        # không được đẩy chúng ra khỏi phần gửi cho model.
        rows.sort(key=lambda row: 0 if row[1]["role"][2:] in _CONTENT else 1 if row[1]["role"][2:] in ACTIONABLE else 2)
        self.elements, self._raw = {}, {}
        for key, el, raw in rows[:MAX_ELEMENTS]:
            n = self._ids.setdefault(key, len(self._ids) + 1)
            self.elements[n], self._raw[n] = el, raw
        return self.elements

    def read(self, limit: int = 60_000) -> str:
        """Chữ của cả trang theo thứ tự đọc, kể cả phần chưa cuộn tới. Liên kết ghi `[chữ](địa chỉ)`."""
        request = self.uia.CreateCacheRequest()
        for prop in (_NAME, _TYPE, _VALUE_TEXT, _PASSWORD):
            request.AddProperty(prop)
        kinds = self.uia.CreatePropertyCondition(_TYPE, 50020)
        for kind in (50005, 50000):  # liên kết, nút
            kinds = self.uia.CreateOrCondition(kinds, self.uia.CreatePropertyCondition(_TYPE, kind))
        try:
            root = self.uia.ElementFromHandle(wintypes.HWND(self.hwnd))
            # Trình duyệt: chỉ lấy nội dung trang, bỏ thanh công cụ.
            page = root.FindFirst(4, self.uia.CreatePropertyCondition(_TYPE, 50030)) or root
            found = page.FindAllBuildCache(4, kinds, request)
        except (comtypes.COMError, ValueError) as exc:
            raise LaneError("ứng dụng không trả lời UI Automation") from exc
        out, size, link = [], 0, ""
        for i in range(found.Length):
            try:
                raw = found.GetElement(i)
                name, kind = clean(raw.CachedName), raw.CachedControlType
                url = raw.GetCachedPropertyValue(_VALUE_TEXT) if kind == 50005 else ""
                if raw.CachedIsPassword:
                    continue
            except comtypes.COMError:
                continue
            if not name or (kind == 50020 and name in link):  # chữ nằm trong liên kết vừa ghi
                continue
            if kind == 50000:
                if len(name) < 40:  # nút ngắn là điều khiển; nút dài thường là cả một thẻ nội dung
                    continue
                link = name
            if kind == 50005:
                link = name
                name = f"[{name}]({url})" if isinstance(url, str) and url.startswith("http") else name
            size += len(name) + 1
            if size > limit:
                out.append("...")
                break
            out.append(name)
        return "\n".join(out)

    def _pattern(self, raw, pattern: int, interface: str):
        try:
            unknown = raw.GetCachedPattern(pattern)
            return unknown.QueryInterface(getattr(self.lib, interface)) if unknown else None
        except (comtypes.COMError, ValueError):
            return None

    def _native(self, n: int) -> int | None:
        hwnd = self._raw[n].CachedNativeWindowHandle
        return hwnd if hwnd and win.user32.GetAncestor(hwnd, 2) == self.hwnd else None

    def may_hit_password(self, target: int) -> bool:
        """Gõ thẳng vào `target` có thể rơi vào ô mật khẩu không. Không chắc thì coi là có."""
        if not any(el.get("password") for el in self.elements.values()):
            return False
        owners = [self.elements[n] for n, raw in self._raw.items() if raw.CachedNativeWindowHandle == target]
        return not owners or any(el.get("password") for el in owners)

    def centre(self, n: int) -> tuple[int, int]:
        el = self.elements[n]
        return el["x"] + el["w"] // 2, el["y"] + el["h"] // 2

    def press(self, n: int) -> None:
        raw = self._raw[n]
        native = self._native(n)
        if native and "button" in win.class_name(native).lower():
            # Nút Win32: Invoke chờ tới khi xử lý xong, nên nút mở hộp thoại sẽ khoá UIA
            # của cả ứng dụng. Thông điệp gửi đi thì không chờ.
            win.press_button(native)
            return
        steps = (
            (_INVOKE, "IUIAutomationInvokePattern", "Invoke"),
            (_TOGGLE, "IUIAutomationTogglePattern", "Toggle"),
            (_SELECT, "IUIAutomationSelectionItemPattern", "Select"),
            (_EXPAND, "IUIAutomationExpandCollapsePattern", "Expand"),
        )
        for pattern, interface, method in steps:
            handler = self._pattern(raw, pattern, interface)
            if not handler:
                continue
            try:
                getattr(handler, method)()
                return
            except comtypes.COMError as exc:
                code = exc.hresult & 0xFFFFFFFF
                if code == 0x80131505:  # UIA_E_TIMEOUT: nút đã nhận lệnh và đang mở hộp thoại
                    return
                if code == 0x80040201:  # UIA_E_ELEMENTNOTAVAILABLE
                    raise LaneError(f"phần tử #{n} đã thay đổi") from exc
        win.click(self.hwnd, *self.centre(n))

    def focus(self, n: int) -> None:
        # Không gọi SetFocus của UIA: nó kéo cửa sổ lên trước mặt người dùng.
        win.click(self.hwnd, *self.centre(n))

    def _fill_excel(self, n: int, text: str) -> None:
        raw = self._raw[n]
        root = self.uia.ElementFromHandle(wintypes.HWND(self.hwnd))
        same = self.uia.CreateAndCondition(
            self.uia.CreatePropertyCondition(_NAME, raw.CachedName), self.uia.CreatePropertyCondition(_TYPE, 50029)
        )

        def now(prop: int):
            # Phải tìm lại ô mỗi lần: phần tử đang giữ có thể trả trạng thái cũ.
            return root.FindFirst(4, same).GetCurrentPropertyValue(prop)

        def until(check, seconds: float) -> bool:
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                try:
                    if check():
                        return True
                except (comtypes.COMError, ValueError):  # Excel đang bận
                    pass
                time.sleep(0.03)
            return False

        def plain(s: str | None) -> str:
            return "".join(c for c in s or "" if c.isalnum()).casefold()

        before = now(_VALUE_TEXT)
        for _ in range(3):
            win.click(self.hwnd, *self.centre(n))
            # Gõ trước khi Excel chọn xong ô thì chữ rơi mất.
            if not until(lambda: now(_IS_SELECTED), 1.5):
                continue
            win.type_text(self.hwnd, text)
            win.press(self.hwnd, ["return"])
            # Excel có thể định dạng lại (350000 -> 350,000) hoặc tính công thức.
            if until(lambda: (got := now(_VALUE_TEXT)) != before or plain(got) == plain(text), 1.5):
                return
        raise LaneError(f"Excel không nhận chữ ở ô #{n}")

    def fill(self, n: int, text: str) -> None:
        if self.elements[n].get("password"):
            raise LaneError("ô mật khẩu: người dùng phải tự nhập")
        if self.elements[n]["role"] == "AXCell" and win.class_name(self.hwnd) == "XLMAIN":
            # Excel nhận SetValue và đọc lại đúng chữ đó, nhưng không ghi gì vào bảng tính.
            self._fill_excel(n, " ".join(text.split()))
            return
        native = self._native(n)
        handler = self._pattern(self._raw[n], _VALUE, "IUIAutomationValuePattern")
        if handler:
            try:
                if handler.CurrentIsReadOnly:
                    raise LaneError(f"ô #{n} chỉ đọc")
                if not (native and "edit" in win.class_name(native).lower()):
                    handler.SetValue(text)
                    return
            except comtypes.COMError:
                pass
        if native and "edit" in win.class_name(native).lower():
            win.replace_text(native, text)
            return
        if native is None:
            win.click(self.hwnd, *self.centre(n))
        win.type_text(self.hwnd, text, native)


def initialize() -> None:
    """Gọi một lần ở đầu mỗi luồng của làn."""
    comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)


_warm_lock = threading.Lock()
_mta = ctypes.c_void_p()


def warm() -> None:
    """Khởi tạo UI Automation một lần, trên một luồng, trước khi các làn cùng dùng.

    Nhiều luồng cùng khởi tạo lần đầu thì CreateCacheRequest trả E_FAIL. MTA phải sống
    suốt tiến trình: nếu nó đóng khi làn cuối kết thúc, việc giải phóng đối tượng COM
    còn sót lại sẽ làm sập tiến trình.
    """
    with _warm_lock:
        if _mta.value:
            return
        lib, errors = _module(), []

        def first() -> None:
            try:
                initialize()
                _create(lib).CreateCacheRequest()
            except (OSError, comtypes.COMError) as exc:
                errors.append(exc)

        ctypes.OleDLL("ole32").CoIncrementMTAUsage(ctypes.byref(_mta))
        thread = threading.Thread(target=first)
        thread.start()
        thread.join()
        if errors:
            raise LaneError("UI Automation không khởi động được") from errors[0]
