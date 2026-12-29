"""Cảnh demo: một agent quản lý và bốn agent điều khiển bốn ứng dụng cùng lúc.

    .venv\\Scripts\\python.exe hub\\demo\\team.py --video demo.mp4

Phông nền che toàn bộ màn hình chính và Chrome dùng hồ sơ trống, nên video không có gì của
người quay. Agent chạy thật với gói Claude; `pace` chỉ thêm một nhịp nghỉ cho dễ nhìn.
"""

import argparse
import ctypes
import os
import queue
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path

import comtypes.client
from jarvis_hub import uia, win
from jarvis_hub.__main__ import quit_now
from jarvis_hub.lanes import Engine
from jarvis_hub.manager import run_team
from jarvis_hub.overlay import COLORS

HERE = Path(__file__).parent
OFFICE = Path(os.environ["ProgramFiles"]) / "Microsoft Office/root/Office16"
CHROME = Path(os.environ["ProgramFiles"]) / "Google/Chrome/Application/chrome.exe"
GOAL = (
    "Khách An ở Đà Nẵng mua 12 bàn phím cơ, đơn giá 45 đô la. Lưu phiếu khách hàng, tính thành tiền bằng máy tính, "
    "nhập đơn vào dòng 2 của bảng Excel, và viết vào Word, trên cùng một dòng: 'Cảm ơn An đã chọn 12 bàn phím cơ. Tổng cộng là "
    "540 đô la.' Không lưu tệp Excel và Word."
)
APPS = ["Chrome", "Máy tính", "Excel", "Word"]
PANEL, BAR, W, H = 440, 46, 1920, 1030
CW, CH = (W - PANEL) // 2, H // 2
BG, CARD, FG, DIM = "#0e1420", "#182133", "#eef3fb", "#8fa0ba"
SetWindowPos = ctypes.WinDLL("user32").SetWindowPos
SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *[ctypes.c_int] * 4, ctypes.c_uint]


def cell(i: int) -> tuple[int, int]:
    return PANEL + (i % 2) * CW, (i // 2) * CH


def short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def mask(path: Path) -> None:
    """Nhãn màu ghép vào video, che thanh tiêu đề (nơi Office hiện tên tài khoản) trên mọi khung hình."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("segoeuib.ttf", 21)
    for i, app in enumerate(APPS):
        x, y = cell(i)
        draw.rectangle((x, y, x + CW, y + BAR), fill=COLORS[i])
        draw.text((x + 16, y + 9), f"Agent {i + 1} · {app}", fill="#101010", font=font)
    image.save(path)


def close_side_panel(hwnd: int) -> None:
    """Đóng bảng Copilot mà Word tự mở, để thấy trang giấy."""
    tree = uia.Tree(hwnd)
    top = win.rect(hwnd)[1]
    for _ in range(4):  # bảng này có thể báo lỗi, mỗi lần một nút đóng
        n = next((n for n, el in tree.refresh().items() if el.get("title") == "Close" and el["y"] > top + 100), None)
        if n is None:
            return
        tree.press(n)
        time.sleep(0.8)


def excel_values(hwnd: int, cells: str):
    """Mô hình đối tượng của đúng cửa sổ Excel này. CoGetObject có thể mở bản khác từ đĩa."""
    from ctypes import wintypes

    import comtypes.automation
    import comtypes.client

    user32 = ctypes.WinDLL("user32")
    user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowExW.restype = wintypes.HWND
    grid = user32.FindWindowExW(user32.FindWindowExW(hwnd, None, "XLDESK", None), None, "EXCEL7", None)
    found = ctypes.POINTER(comtypes.automation.IDispatch)()
    ctypes.oledll.oleacc.AccessibleObjectFromWindow(
        wintypes.HWND(grid), 0xFFFFFFF0, ctypes.byref(comtypes.automation.IDispatch._iid_), ctypes.byref(found)
    )
    return comtypes.client.dynamic.Dispatch(found).ActiveSheet.Range(cells).Value2


def truth(windows: list) -> dict:
    """Đọc thẳng kết quả trong từng ứng dụng, không dựa vào lời agent."""
    texts = {}
    for name, w in (("form", windows[0]), ("calc", windows[1])):
        texts[name] = [el["title"] for el in uia.Tree(w.hwnd).refresh().values() if el["role"] == "AXText" and "title" in el]
    return {
        "Phiếu": [t for t in texts["form"] if "Đã lưu" in t],
        "Máy tính": [t for t in texts["calc"] if "Display" in t],
        "Excel": excel_values(windows[2].hwnd, "A2:E2"),
    }


def workbook(path: Path) -> None:
    excel = comtypes.client.CreateObject("Excel.Application", dynamic=True)
    book = excel.Workbooks.Add()
    sheet = book.Worksheets(1)
    sheet.Range("A1:E1").Value2 = ("Khách hàng", "Sản phẩm", "Số lượng", "Đơn giá", "Thành tiền")
    sheet.Range("A1:E1").Font.Bold = True
    sheet.Range("A:E").ColumnWidth = 14
    sheet.Range("D:E").NumberFormat = "#,##0"
    book.SaveAs(str(path), 51)
    book.Close(False)
    excel.Quit()


def opened(command: list[str], match, known: set[int]):
    """Mở một ứng dụng và trả về đúng cửa sổ mới của nó."""
    subprocess.Popen(command)
    end = time.monotonic() + 25
    while time.monotonic() < end:
        for w in win.windows():
            if w.hwnd not in known and match(w):
                known.add(w.hwnd)
                return w
        time.sleep(0.2)
    raise SystemExit(f"không mở được {command[0]}")


class Stage:
    def __init__(self) -> None:
        self.inbox: queue.SimpleQueue = queue.SimpleQueue()
        self.root = root = tk.Tk()
        root.overrideredirect(True)
        root.configure(bg=BG)
        root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")
        root.attributes("-topmost", True)
        panel = tk.Frame(root, bg=BG, width=PANEL, height=H)
        panel.place(x=0, y=0)
        text = lambda parent, size, color=FG, bold=False: tk.Label(  # noqa: E731
            parent,
            bg=parent["bg"],
            fg=color,
            font=("Segoe UI", size, "bold" if bold else "normal"),
            justify="left",
            anchor="w",
        )
        head = text(panel, 20, bold=True)
        head.configure(text="Agent quản lý")
        head.place(x=24, y=18)
        self.state = text(panel, 12, "#7fd1ff")
        self.state.place(x=24, y=58)
        goal = text(panel, 11, DIM)
        goal.configure(text="Mục tiêu: " + GOAL, wraplength=PANEL - 48)
        goal.place(x=24, y=90)
        self.jobs, self.states = [], []
        for i, app in enumerate(APPS):
            card = tk.Frame(panel, bg=CARD, width=PANEL - 48, height=148, highlightthickness=0)
            card.place(x=24, y=232 + i * 158)
            tk.Frame(card, bg=COLORS[i], width=6, height=148).place(x=0, y=0)
            name = text(card, 13, COLORS[i], True)
            name.configure(text=f"Agent {i + 1} · {app}")
            name.place(x=18, y=8)
            job, state = text(card, 10), text(card, 10, DIM)
            job.configure(wraplength=PANEL - 86)
            state.configure(wraplength=PANEL - 86)
            job.place(x=18, y=36)
            state.place(x=18, y=104)
            self.jobs.append(job)
            self.states.append(state)
        self.final = text(panel, 11, "#7ee2a8", True)
        self.final.configure(wraplength=PANEL - 48)
        self.final.place(x=24, y=872)

    def arrange(self, windows: list) -> None:
        for i, w in enumerate(windows):
            x, y = cell(i)
            win.user32.ShowWindow(w.hwnd, 9)
            SetWindowPos(w.hwnd, -1, x - 7, y, CW + 14, CH + 7, 0x10)

    def tick(self) -> None:
        while not self.inbox.empty():
            job = self.inbox.get()
            if job is None:
                self.root.destroy()
                return
            job()
        self.root.after(30, self.tick)


def play(stage: Stage, video: str, provider: str) -> None:
    uia.initialize()
    put = stage.inbox.put
    folder = Path(tempfile.mkdtemp(prefix="jarvis-demo-"))
    os.environ["JARVIS_ONE_HOME"] = str(folder / "home")  # không dùng và không để lại macro đã học
    workbook(folder / "don-hang.xlsx")
    known = {w.hwnd for w in win.windows()}
    chrome = [str(CHROME), f"--user-data-dir={folder / 'chrome'}", "--no-first-run", "--no-default-browser-check"]
    chrome += [
        "--disable-sync",
        "--force-renderer-accessibility",
        "--disable-features=Translate,CalculateNativeWinOcclusion",
        "--disable-backgrounding-occluded-windows",
    ]
    windows = [
        opened([*chrome, "--app=" + (HERE / "form.html").as_uri()], lambda w: "Phiếu" in w.title, known),
        opened(["explorer.exe", "calculator:"], lambda w: w.cls == "ApplicationFrameWindow", known),
        opened([str(OFFICE / "EXCEL.EXE"), "/x", str(folder / "don-hang.xlsx")], lambda w: "don-hang" in w.title, known),
        opened([str(OFFICE / "WINWORD.EXE"), "/w", "/q"], lambda w: w.cls == "OpusApp" and "Document" in w.title, known),
    ]
    put(lambda: stage.arrange(windows))
    time.sleep(3)
    close_side_panel(windows[3].hwnd)
    put(lambda: stage.arrange(windows))  # Chrome tự đặt lại cửa sổ lúc vừa mở
    time.sleep(1.5)
    mask(folder / "mask.png")
    os.environ["JARVIS_CURSOR_HOLD_S"] = "60"  # con trỏ đứng yên khi agent đang nghĩ, không ẩn đi
    engine = Engine(confirm=lambda text: print("HỎI:", text) or False)
    engine.pace = 1.0  # cho người xem kịp nhìn
    words = {"think": "đang suy nghĩ…", "done": "✓ ", "failed": "✗ "}

    def event(lane: int, kind: str, text: str) -> None:
        line = short(words.get(kind, "") + text, 100)
        print(f"{time.monotonic() - t0:6.2f}s agent {lane + 1} {kind} {text}")
        color = {"done": "#7ee2a8", "failed": "#ff8a8a"}.get(kind, DIM)
        put(lambda: stage.states[lane].configure(text=line, fg=color))

    def planned(tasks: list) -> None:
        put(lambda: stage.state.configure(text="Đã giao việc, đang theo dõi 4 agent"))
        for i, w in enumerate(windows):
            for t in tasks:
                if t.window == w.hwnd:
                    print("giao", i + 1, t.do)
                    left, top, right, bottom = win.rect(w.hwnd)
                    engine.overlay.show(i, (left + right) // 2, (top + bottom) // 2 + 40, f"Agent {i + 1}")
                    put(lambda i=i, t=t: stage.jobs[i].configure(text=short(t.do, 150)))

    engine.on_event = event
    recorder = None
    if video:
        recorder = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "gdigrab", "-framerate", "30", "-offset_x", "0", "-offset_y", "0"]
            + [
                "-video_size",
                f"{W}x{H}",
                "-i",
                "desktop",
                "-i",
                str(folder / "mask.png"),
                "-filter_complex",
                "overlay",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
            ]
            + ["-pix_fmt", "yuv420p", "-movflags", "+faststart", video],
            stdin=subprocess.PIPE,
        )
        time.sleep(2)
    t0 = time.monotonic()
    try:
        put(lambda: stage.state.configure(text="Đang chia việc…"))
        summary, results = run_team(engine, GOAL, windows, provider, on_plan=planned)
        print("tổng kết:", summary, [(r.ok, r.via, r.turns, r.tokens_in + r.tokens_out, r.ms) for r in results])
        put(lambda: stage.state.configure(text=f"Đã kiểm tra xong sau {time.monotonic() - t0:.0f} giây"))
        put(lambda: stage.final.configure(text=summary))
        time.sleep(4)
        print("thực tế:", truth(windows))
    finally:
        if recorder:
            recorder.communicate(b"q", 20)
        engine.close()
        # Chỉ đóng những tiến trình do demo mở; máy tính là app hệ thống nên đóng cửa sổ.
        win.post(windows[1].hwnd, 0x10, 0, 0)
        for w in (windows[0], windows[2], windows[3]):
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(w.pid)], capture_output=True)
        put(None)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--video", default="")
    p.add_argument("--provider", default="claudecode:sonnet")
    a = p.parse_args()
    stage = Stage()

    def work() -> None:
        try:
            play(stage, a.video, a.provider)
        except BaseException:
            import traceback

            traceback.print_exc()
            stage.inbox.put(None)

    threading.Thread(target=work, daemon=True).start()
    stage.tick()
    stage.root.mainloop()
    time.sleep(1)
    quit_now(0)


if __name__ == "__main__":
    main()
