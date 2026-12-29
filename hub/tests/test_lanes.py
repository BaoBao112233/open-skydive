"""Chạy thật trên desktop, chỉ trong các cửa sổ do bộ test tự mở."""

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
