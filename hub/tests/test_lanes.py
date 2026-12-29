"""Chạy thật trên desktop, chỉ trong các cửa sổ do bộ test tự mở."""

import ctypes
import time

import pytest
from jarvis_hub import win
from jarvis_hub.lanes import Engine, Task
from openskydive.providers.fake import FakeProvider

pytestmark = pytest.mark.desktop


@pytest.fixture
def engine():
    asked = []
    models = []

    def make(answer=False, script=None, delay=0.0):
        def provider(spec):
            models.append(FakeProvider(script=script, first_token_s=delay))
            return models[-1]

        e = Engine(overlay=False, confirm=lambda t: asked.append(t) or answer, provider_factory=provider)
        e.asked, e.models = asked, models
        made.append(e)
        return e

    made = []
    yield make
    for e in made:
        e.close()


def lines(engine, hwnd):
    return "\n".join(engine.look(hwnd)["elements"])


def test_four_cursors_at_once_and_the_real_one_stays(engine, forms, cursor):
    e = engine()
    front, before = win.user32.GetForegroundWindow(), cursor()
    results = e.run([Task(f"điền ô Tên là Người {i} rồi bấm nút Lưu", h) for i, h in enumerate(forms)])
    assert [(r.ok, r.via, r.tokens_in) for r in results] == [(True, "instant", 0)] * 4, results
    for i, h in enumerate(forms):
        assert f"đã lưu Người {i}" in lines(e, h)
    if cursor() == before:  # người dùng có thể đang tự di chuột
        time.sleep(0.4)
        assert win.user32.GetForegroundWindow() not in forms or front in forms


def test_focus_goes_back_to_the_user(engine, forms):
    e = engine()
    if win.user32.GetForegroundWindow() in forms:
        pytest.skip("cửa sổ thử đang ở trước từ đầu")
    for _ in range(5):
        assert e.run([Task("điền ô Tên là An rồi bấm nút Lưu", h) for h in forms])[0].ok
        time.sleep(0.4)
        assert win.user32.GetForegroundWindow() not in forms


def test_typing_follows_the_field_the_lane_clicked(engine, forms):
    n = _ids(engine(), forms[3])["Tên"]
    r = engine(script=[f'focus {n}\ntype "xyz"\ndone "xong"']).run([Task("gõ vào ô", forms[3])], "fake:x")[0]
    assert r.ok and any("xyz" in c for c in r.changes), r


def test_read_returns_text_but_no_password(engine, forms):
    text = engine().read(forms[0])
    assert "lưu" in text and "bi-mat" not in text


def test_risky_button_asks_and_no_means_no(engine, forms):
    e = engine(answer=False)
    r = e.run([Task("bấm nút Xóa", forms[0])])[0]
    assert not r.ok and len(e.asked) == 1 and 'button "Xóa"' in e.asked[0]
    assert "đã xóa" not in lines(e, forms[0])
    assert engine(answer=True).run([Task("bấm nút Xóa", forms[0])])[0].ok
    assert "đã xóa" in lines(e, forms[0])


def test_password_is_never_read_or_typed(engine, forms):
    e = engine()
    text = lines(e, forms[0])
    assert "(password)" in text and "bi-mat" not in text
    n = next(x.split()[0] for x in text.splitlines() if "(password)" in x)
    r = engine(answer=True, script=[f'type {n} "abc"\ndone "xong"']).run([Task("nhập giúp", forms[0])], "fake:x")[0]
    assert not r.ok


def _ids(e, hwnd):
    out = {}
    for x in e.look(hwnd)["elements"]:
        for name in ("Tên", "Lưu", "Hộp thoại"):
            if f'"{name}"' in x or f'"&{name}"' in x:
                out[name] = x.split()[0]
    return out


def test_model_then_macro_without_a_model(engine, forms):
    ids = _ids(engine(), forms[1])
    script = [f'type {ids["Tên"]} "Bình"\npress {ids["Lưu"]}\ndone "đã lưu"']
    e = engine(script=script)
    task = Task("ghi tên Bình vào biểu mẫu và lưu lại", forms[1])
    first = e.run([task], "fake:x")[0]
    assert first.ok and first.via == "model" and any("đã lưu Bình" in c for c in first.changes), first
    calls = len(e.models)
    again = e.run([task], "fake:x")[0]
    assert again.ok and again.via == "macro" and again.tokens_in == 0 and len(e.models) == calls
    assert any("đã lưu Bình" in c for c in again.changes)


def test_content_the_model_made_up_is_not_a_macro(engine, forms):
    ids = _ids(engine(), forms[1])
    e = engine(script=[f'type {ids["Tên"]} "trả lời tự nghĩ"\ndone "xong"'])
    task = Task("trả lời tin mới nhất", forms[1])
    assert e.run([task], "fake:x")[0].via == "model"
    assert e.run([task], "fake:x")[0].via == "model"


def test_modal_dialog_does_not_hang_the_lane(engine, forms):
    e = engine()
    start = time.monotonic()
    r = e.run([Task("bấm nút Hộp thoại", forms[2])])[0]
    assert r.ok and time.monotonic() - start < 6
    box = next(w for w in win.windows() if w.title.endswith(" hộp"))
    assert e.run([Task("bấm nút OK", box.hwnd)])[0].ok


def test_pixels_reach_a_canvas(engine, forms):
    left, top, *_ = win.rect(forms[0])
    e = engine()
    win.click(forms[0], left + 100, top + 260)
    time.sleep(0.2)
    assert "bấm " in lines(e, forms[0])


def test_capture_works_behind_other_windows(forms):
    im = win.capture(forms[3])
    assert im.width > 200 and len(im.getcolors(1 << 20)) > 5


def test_stop_reaches_a_waiting_model(engine, forms):
    import threading

    e = engine(script=["done"], delay=20)
    threading.Timer(0.5, e.stop_event.set).start()
    start = time.monotonic()
    r = e.run([Task("nghĩ thật lâu", forms[0])], "fake:x")[0]
    assert not r.ok and "dừng" in r.summary and time.monotonic() - start < 3


def test_same_window_is_never_shared(engine, forms):
    e = engine()
    rs = e.run([Task(f"điền ô Tên là {c * 5} rồi bấm nút Lưu", forms[0]) for c in "abc"])
    assert all(r.ok for r in rs)
    for r, c in zip(rs, "abc"):
        assert any(f"đã lưu {c * 5}" in x for x in r.changes), rs


def test_dry_run_touches_nothing(engine, forms):
    e = engine()
    before = lines(e, forms[0])
    r = e.run([Task("bấm nút Lưu", forms[0])], dry_run=True)[0]
    assert r.ok and "press" in r.summary and lines(e, forms[0]) == before


def test_ambiguous_or_missing_window(engine, forms):
    rs = engine().run([Task("bấm nút Lưu", "Jarvis thử"), Task("bấm nút Lưu", "không có đâu")])
    assert "nhiều cửa sổ" in rs[0].summary and "không thấy" in rs[1].summary


def test_focus_cannot_press_a_button(engine, forms):
    e = engine()
    n = next(x.split()[0] for x in e.look(forms[2])["elements"] if '"Xóa"' in x)
    r = engine(script=[f'focus {n}\ndone "xong"']).run([Task("xem thử", forms[2])], "fake:x")[0]
    assert not r.ok and "đã xóa" not in lines(e, forms[2])


@pytest.mark.parametrize("key", ["del", "delete", "forwarddelete", "return", "space"])
def test_keys_that_delete_or_send_ask(engine, forms, key, monkeypatch):
    if key == "space":  # phím cách chỉ vô hại khi đang ở ô nhập
        monkeypatch.setattr(win, "class_name", lambda h: "Button")
    e = engine(answer=False, script=[f'press {key}\ndone "xong"'])
    r = e.run([Task("dọn mục đang chọn", forms[2])], "fake:x")[0]
    assert not r.ok and len(e.asked) == 1


def test_a_confirmed_step_is_asked_again_every_time(engine, forms):
    e = engine(answer=True, script=['press del\ndone "xong"'])
    for _ in range(2):
        r = e.run([Task("dọn mục đang chọn", forms[2])], "fake:x")[0]
        assert r.ok and r.via == "model"
    assert len(e.asked) == 2


def test_backspace_macro_stays_backspace():
    from jarvis_hub.lanes import _KEY_NAMES
    from openskydive.commands import parse_line

    for key in ("backspace", "del", "return", "tab"):
        keys = parse_line(f"press {key}").args["keys"]
        again = parse_line("press " + "+".join(_KEY_NAMES.get(k, k) for k in keys)).args["keys"]
        assert keys == again


def test_escape_twice_works_while_a_lane_is_acting(engine, monkeypatch):
    import threading

    e = engine()
    t0 = time.monotonic()
    monkeypatch.setattr(
        win.user32, "GetAsyncKeyState", lambda vk: -32768 if vk == 0x1B and int((time.monotonic() - t0) / 0.1) % 2 else 0
    )
    front = win.user32.GetForegroundWindow()
    e._quiet.add(win.pid_of(front))
    e._acted[win.pid_of(front)] = float("inf")
    done = threading.Event()
    threading.Thread(target=e._watch, args=(done,), daemon=True).start()
    assert e.stop_event.wait(2)
    done.set()


def test_open_never_adopts_someone_elses_window(engine, monkeypatch):
    """Hai cửa sổ mới, không cái nào mang tên cần mở: báo lỗi thay vì chọn bừa."""
    real = win.windows()
    extra = [win.Window(1, 1, "Khác", "khac.exe", "x"), win.Window(2, 2, "Lạ", "la.exe", "x")]
    opened = []
    monkeypatch.setattr("openskydive.act.windows.open_windows_app", opened.append)
    monkeypatch.setattr(win, "windows", lambda: real + (extra if opened else []))
    r = engine().run([Task("mở notepad")])[0]
    assert opened and not r.ok and "nhiều cửa sổ" in r.summary


def test_jarvis_windows_are_off_limits():
    import subprocess
    import sys

    p = subprocess.Popen([sys.executable, "-m", "jarvis_hub", "ask"], stdin=subprocess.PIPE)
    try:
        p.stdin.write(b'{"text": "th\\u1eed"}\n')
        p.stdin.flush()
        hwnd = 0
        for _ in range(100):
            hwnd = win.user32.FindWindowW(None, win.ASK_TITLE)
            if hwnd:
                break
            time.sleep(0.05)
        assert hwnd and win.ASK_TITLE not in [w.title for w in win.windows()]
        with pytest.raises(win.LaneError):
            win.find_window(int(hwnd))
        time.sleep(1)
        win.post(hwnd, win.WM_CHAR, ord("y"), 1)  # phím chữ không được tính là đồng ý
        win.post(hwnd, win.WM_KEYDOWN, ord("Y"), 1)
        time.sleep(0.3)
        assert p.poll() is None
        p.stdin.close()  # việc bị dừng: hộp tự đóng, tính là Không
        assert p.wait(5) == 0
    finally:
        p.kill()


def test_manager_gives_each_agent_its_window_and_retries_only_failures(engine, forms):
    import json

    from jarvis_hub.manager import run_team

    replies = [
        json.dumps(
            {"tasks": [{"window": 1, "do": "điền ô Tên là An rồi bấm nút Lưu"}, {"window": 2, "do": "bấm nút Không Có"}]}
        ),
        'done "FAILED: không có nút đó"',
        json.dumps(
            {
                "redo": [{"window": 1, "do": "bấm nút Lưu"}, {"window": 2, "do": "điền ô Tên là Bình rồi bấm nút Lưu"}],
                "summary": "x",
            }
        ),
        json.dumps({"redo": [], "summary": "Đã lưu An và Bình"}),
    ]
    e = engine()
    e._provider = lambda spec: FakeProvider(script=[replies.pop(0)])
    plans, events = [], []
    e.on_event = lambda *a: events.append(a)
    windows = [win.find_window(h) for h in forms[:2]]
    summary, results = run_team(
        e, "ghi An và Bình", windows, "fake:x", on_plan=lambda t: plans.append([x.window for x in t])
    )
    assert summary == "Đã lưu An và Bình" and [r.ok for r in results] == [True, True], results
    assert plans == [forms[:2], [forms[1]]]  # việc đã xong không bị làm lại
    assert "đã lưu Bình" in lines(e, forms[1]) and {i for i, *_ in events} == {0, 1}


def test_manager_never_works_around_a_refusal(engine, forms):
    import json

    from jarvis_hub.manager import run_team

    replies = [
        json.dumps({"tasks": [{"window": 1, "do": "bấm nút Xóa"}]}),
        json.dumps({"redo": [{"window": 1, "do": "bấm nút Lưu"}], "summary": "bị từ chối"}),
    ]
    e = engine(answer=False)
    e._provider = lambda spec: FakeProvider(script=[replies.pop(0)])
    plans = []
    _, results = run_team(e, "xóa", [win.find_window(forms[0])], "fake:x", on_plan=plans.append)
    assert len(plans) == 1 and results[0].refused and not results[0].ok


def test_excel_cell_is_really_written(engine, tmp_path):
    """Excel nhận SetValue của UIA rồi bỏ đi mà không báo lỗi, nên phải đọc thẳng bảng tính."""
    import os
    import subprocess

    exe = os.path.expandvars(r"%ProgramFiles%\Microsoft Office\root\Office16\EXCEL.EXE")
    if not os.path.exists(exe):
        pytest.skip("cần Excel")
    book = tmp_path / "jarvis-thu.csv"
    book.write_text("Ten,So\n", encoding="ascii")
    proc = subprocess.Popen([exe, "/x", str(book)])
    try:
        end = time.monotonic() + 30
        while not (found := [w for w in win.windows() if "jarvis-thu" in w.title]) and time.monotonic() < end:
            time.sleep(0.2)
        hwnd = found[0].hwnd
        e = engine()
        while not (ids := _cells(e, hwnd)).get("B2") and time.monotonic() < end:
            time.sleep(0.3)
        e._provider = lambda spec: FakeProvider(script=[f'type {ids["A2"]} "An Nhiên"\ntype {ids["B2"]} "12"\ndone "xong"'])
        r = e.run([Task("nhập dòng 2", hwnd)], "fake:x")[0]
        assert r.ok, r
        assert _excel_values(hwnd, "A2:B2") == (("An Nhiên", 12.0),)
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)


def _excel_values(hwnd, cells):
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


def _cells(e, hwnd):
    rows = (x.split(maxsplit=2) for x in e.look(hwnd)["elements"])
    return {r[2].split('"')[1]: r[0] for r in rows if r[1] == "cell" and '"' in r[2]}


def test_a_blind_result_is_sent_back_to_the_model(engine, forms):
    n = _ids(engine(), forms[2])["Tên"]
    replies = [f'type {n} "1035"\ndone "kết quả là 540"', 'done "kết quả là 1035"']
    e = engine()
    e._provider = lambda spec: FakeProvider(script=replies)
    r = e.run([Task("gõ số vào ô", forms[2])], "fake:x")[0]
    assert r.ok and r.summary == "kết quả là 1035" and r.turns == 2, r
