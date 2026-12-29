"""Con trỏ ảo: mỗi làn một mũi tên màu riêng, chỉ để nhìn, chuột xuyên qua.

Chạy ở tiến trình riêng và nhận từng dòng JSON qua stdin, nên lỗi vẽ không ảnh
hưởng tới các làn, và nó tự tắt khi tiến trình cha đóng.
"""

from __future__ import annotations

import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time

from .win import OVERLAY_TITLE

COLORS = ("#ff4d6d", "#2ec4ff", "#ffb703", "#38d996", "#b388ff", "#ff8fab", "#8ecae6", "#f4f1bb")
KEY = "#010203"  # màu được đục trong suốt
GLIDE_S, HIDE_AFTER_S = 0.14, 2.5


class Overlay:
    """Phía gửi. Không bao giờ làm chậm hay làm hỏng một thao tác."""

    def __init__(self, enabled: bool = True):
        self.enabled, self.proc = enabled, None
        self.queue: queue.Queue = queue.Queue(64)
        self.thread: threading.Thread | None = None

    def show(self, lane: int, x: int, y: int, label: str) -> None:
        if not self.enabled:
            return
        if self.thread is None:
            self.thread = threading.Thread(target=self._send, daemon=True)
            self.thread.start()
        try:
            self.queue.put_nowait((lane, x, y, label))
        except queue.Full:
            pass  # tiến trình vẽ đang kẹt: bỏ hình, không bắt làn đợi

    def _send(self) -> None:
        while (item := self.queue.get()) is not None:
            lane, x, y, label = item
            try:
                if self.proc is None or self.proc.poll() is not None:
                    self.proc = subprocess.Popen(
                        [sys.executable, "-m", "jarvis_hub", "overlay"],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=0x08000000,
                    )
                line = json.dumps({"lane": lane, "x": x, "y": y, "label": label[:24]}) + "\n"
                self.proc.stdin.write(line.encode())
                self.proc.stdin.flush()
            except (OSError, ValueError):
                self.enabled = False
                return

    def close(self) -> None:
        self.enabled = False
        proc = self.proc
        try:
            self.queue.put_nowait(None)
            if self.thread:
                self.thread.join(1)
            if proc and proc.stdin:
                proc.stdin.close()
                proc.wait(2)
        except (OSError, queue.Full, subprocess.TimeoutExpired):
            if proc:
                proc.kill()


def main() -> None:
    import tkinter as tk

    from openskydive._win32 import ensure_dpi_aware

    ensure_dpi_aware()
    hide_after = float(os.environ.get("JARVIS_CURSOR_HOLD_S") or HIDE_AFTER_S)
    inbox: queue.SimpleQueue = queue.SimpleQueue()

    def read() -> None:
        for line in sys.stdin.buffer:
            try:
                inbox.put(json.loads(line))
            except ValueError:
                continue
        inbox.put(None)

    root = tk.Tk()
    root.withdraw()
    threading.Thread(target=read, daemon=True).start()
    cursors: dict[int, dict] = {}

    def make(lane: int, label: str) -> dict:
        top = tk.Toplevel(root)
        top.title(OVERLAY_TITLE)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.attributes("-transparentcolor", KEY)
        top.configure(bg=KEY)
        color = COLORS[lane % len(COLORS)]
        canvas = tk.Canvas(top, width=190, height=52, bg=KEY, highlightthickness=0)
        canvas.pack()
        canvas.create_polygon(2, 2, 2, 26, 8, 20, 13, 31, 18, 29, 13, 18, 22, 18, fill=color, outline="#ffffff", width=2)
        text = canvas.create_text(30, 38, text=label, anchor="w", fill="#111111", font=("Segoe UI", 9, "bold"))
        x0, y0, x1, y1 = canvas.bbox(text)
        canvas.tag_lower(canvas.create_rectangle(x0 - 6, y0 - 2, x1 + 6, y1 + 2, fill=color, outline="#ffffff"), text)
        top.update_idletasks()
        user32 = ctypes.WinDLL("user32")
        hwnd = user32.GetAncestor(top.winfo_id(), 2)
        # LAYERED | TRANSPARENT | NOACTIVATE | TOOLWINDOW: không nhận chuột, không lấy focus.
        user32.SetWindowLongW(hwnd, -20, user32.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20 | 0x8000000 | 0x80)
        return {"top": top, "pos": None}

    def tick() -> None:
        now = time.monotonic()
        while True:
            try:
                msg = inbox.get_nowait()
            except queue.Empty:
                break
            if msg is None:
                root.destroy()
                return
            lane = int(msg["lane"])
            c = cursors.get(lane) or cursors.setdefault(lane, make(lane, str(msg["label"])))
            end = (int(msg["x"]), int(msg["y"]))
            c.update(start=c["pos"] or end, end=end, t0=now)
            c["top"].deiconify()
        for c in cursors.values():
            if "t0" not in c:
                continue
            k = min(1.0, (now - c["t0"]) / GLIDE_S)
            k = 1 - (1 - k) ** 3
            c["pos"] = tuple(round(a + (b - a) * k) for a, b in zip(c["start"], c["end"]))
            c["top"].geometry("+%d+%d" % c["pos"])
            if now - c["t0"] > hide_after:
                c["top"].withdraw()
                del c["t0"]
        root.after(12, tick)

    tick()
    root.mainloop()
