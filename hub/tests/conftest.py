import ctypes
import os
import subprocess
import sys
import time
import uuid
from ctypes import wintypes
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ONE_HOME", str(tmp_path / "home"))
    for name in list(os.environ):
        if name.endswith("_API_KEY"):
            monkeypatch.delenv(name)
    return tmp_path / "home"


@pytest.fixture(scope="session")
def forms():
    """Bốn cửa sổ WinForms của riêng bộ test, mỗi cái một tiến trình."""
    if sys.platform != "win32":
        pytest.skip("cần Windows")
    from jarvis_hub import win

    tag = uuid.uuid4().hex[:6]
    script = Path(__file__).with_name("fixture.ps1")
    titles = [f"Jarvis thử {tag} {i}" for i in range(4)]
    base = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(script)]
    procs = [
        subprocess.Popen([*base, "-Title", t, "-Index", str(i)], creationflags=0x08000000) for i, t in enumerate(titles)
    ]
    try:
        end = time.monotonic() + 30
        while time.monotonic() < end:
            found = {w.title: w.hwnd for w in win.windows()}
            if all(t in found for t in titles):
                break
            time.sleep(0.1)
        else:
            pytest.skip("không mở được cửa sổ thử (không có desktop?)")
        yield [found[t] for t in titles]
    finally:
        for p in procs:
            p.kill()


@pytest.fixture
def cursor():
    def read():
        p = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
        return p.x, p.y

    return read


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    session.config._jarvis_exit = int(exitstatus)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    # Xem jarvis_hub.__main__.entry: gỡ DLL UI Automation đôi khi treo tiến trình.
    if hasattr(config, "_jarvis_exit"):
        from jarvis_hub.__main__ import quit_now

        quit_now(config._jarvis_exit)
