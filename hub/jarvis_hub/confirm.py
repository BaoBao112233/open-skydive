"""Hộp Cho phép/Không, chạy ở tiến trình riêng.

Không dùng MessageBox: hộp đó nhận phím chữ (Y, C...), nên người dùng đang gõ dở có thể
đồng ý mà không biết. Ở đây chỉ nhận chuột, hoặc Tab rồi phím cách, sau 0,8 giây đầu.
Không trả lời, đóng hộp hoặc dừng việc đều là Không.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time

from .win import ASK_TITLE

YES = 89
TIMEOUT_S = 60


def ask(text: str, stop: threading.Event) -> bool:
    proc = subprocess.Popen(
        [sys.executable, "-m", "jarvis_hub", "ask"],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=0x08000000,
    )
    try:
        proc.stdin.write(json.dumps({"text": text}).encode() + b"\n")
        proc.stdin.flush()
        end = time.monotonic() + TIMEOUT_S + 5
        while time.monotonic() < end and not stop.is_set():
            try:
                return proc.wait(0.05) == YES
            except subprocess.TimeoutExpired:
                continue
        return False
    except OSError:
        return False
    finally:
        try:
            proc.stdin.close()  # tiến trình con tự đóng khi mất stdin
        except OSError:
            pass
        proc.kill()


def main() -> int:
    import tkinter as tk

    from openskydive._win32 import ensure_dpi_aware

    ensure_dpi_aware()
    text = json.loads(sys.stdin.buffer.readline())["text"]
    lost = threading.Event()

    def watch() -> None:
        sys.stdin.buffer.read()
        lost.set()

    threading.Thread(target=watch, daemon=True).start()
    root = tk.Tk()
    root.title(ASK_TITLE)
    root.attributes("-topmost", True)
    root.resizable(False, False)
    answer = [0]
    opened = time.monotonic()

    def finish(code: int) -> None:
        if time.monotonic() - opened > 0.8:
            answer[0] = code
            root.destroy()

    tk.Label(root, text=text, justify="left", wraplength=460, padx=20, pady=16, font=("Segoe UI", 10)).pack()
    row = tk.Frame(root)
    row.pack(anchor="e", padx=16, pady=(0, 14))
    yes = tk.Button(row, text="Cho phép", width=12, command=lambda: finish(YES))
    no = tk.Button(row, text="Không", width=12, command=lambda: finish(0))
    yes.pack(side="left", padx=6)
    no.pack(side="left")
    no.focus_set()
    root.protocol("WM_DELETE_WINDOW", lambda: finish(0))
    root.bind("<Escape>", lambda _: finish(0))

    def tick() -> None:
        if lost.is_set() or time.monotonic() - opened > TIMEOUT_S:
            root.destroy()
        else:
            root.after(100, tick)

    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()
    root.geometry(f"+{(root.winfo_screenwidth() - w) // 2}+{(root.winfo_screenheight() - h) // 3}")
    tick()
    root.mainloop()
    return answer[0]
