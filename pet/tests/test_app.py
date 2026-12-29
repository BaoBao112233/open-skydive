import json
import os
import subprocess
import sys
import time
import tkinter

import pytest

from conftest import PET_DIR, connect


def send(info, op, **args):
    with connect(info["port"]) as sock:
        sock.sendall(json.dumps({"token": info["token"], "op": op, **args}).encode() + b"\n")
        return json.loads(sock.makefile("rb").readline())


def wait_for_info(path, proc):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and proc.poll() is None:
        if path.exists():
            return json.loads(path.read_text())
        time.sleep(0.05)
    pytest.fail(f"pet did not start: {proc.communicate(timeout=5)}")


def test_smoke_start_and_control_end_to_end(tmp_path):
    env = {**os.environ, "JARVIS_ONE_HOME": str(tmp_path)}
    proc = subprocess.Popen([sys.executable, str(PET_DIR / "taskbar_roomba.py"), "--smoke", "30"],
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        info = wait_for_info(tmp_path / "pet.json", proc)
        assert send(info, "ping")["ok"]
        assert {s["id"] for s in send(info, "skins")["skins"]} >= {"jarvis", "miu", "boo"}
        assert send(info, "state", value="working")["ok"]
        assert send(info, "say", text="hello")["ok"]
        assert send(info, "set_skin", id="miu")["ok"]
        reply = send(info, "appearance", height=90, hue=40, saturation=120, opacity=70, name="Bo")
        assert reply == {"ok": True, "height": 90, "hue": 40, "saturation": 120, "opacity": 70, "name": "Bo"}
        assert send(info, "language", value="ja")["ok"]
        assert send(info, "quit")["ok"]
        _out, err = proc.communicate(timeout=20)
    finally:
        proc.kill()
    assert proc.returncode == 0 and "Traceback" not in err, err
    assert not (tmp_path / "pet.json").exists()
    config = json.loads((tmp_path / "pet" / "config.json").read_text(encoding="utf-8"))
    assert (config["skin_id"], config["opacity"], config["ui_lang"]) == ("miu", 70, "ja")


def new_app(module, attempts=3):
    """Tk sometimes fails to read its own scripts when roots are created repeatedly."""
    for attempt in range(attempts):
        try:
            return module.TaskbarRoombaApp(enable_tray=False, smoke=True)
        except tkinter.TclError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.2)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ONE_HOME", str(tmp_path))
    import taskbar_roomba

    instance = new_app(taskbar_roomba)
    instance.auto_hide_fullscreen = False
    errors = []
    instance.root.report_callback_exception = lambda *exc: errors.append(exc)
    yield instance
    instance.quit_app(immediate=True)
    assert not errors


def test_safe_defaults(app):
    assert not app.ambush_enabled and not app.roulette_on_click and not app.music_enabled
    assert app.is_audio_suppressed() and app.tray is None and app.skin_id == "jarvis"


def test_states_change_the_animation_and_done_expires(app):
    for state, clip in (("working", "working"), ("listening", "listening"), ("error", "error"), ("done", "happy")):
        app.set_state(state)
        assert app.main_pet.active_clip["id"] == f"jarvis:{clip}.webp"
    app._state_until = time.monotonic() - 1
    app.tick_assistant_state()
    assert app.assistant_state == "idle" and app.main_pet.reaction_mode is None


def test_skin_import_appearance_and_menus(app, tmp_path):
    from PIL import Image

    Image.new("RGBA", (32, 32), (10, 200, 10, 255)).save(tmp_path / "dot.png")
    skin_id = app.import_skin_path(str(tmp_path / "dot.png"))
    assert app.skin_id == skin_id
    assert app.delete_user_skin(skin_id) and app.skin_id == "jarvis"
    assert not app.delete_user_skin("jarvis")
    app.set_appearance({"hue": 90})
    for lang in ("de", "zh"):
        app.set_language(lang)
        assert app._build_tray_menu() and app.menu.index("end") > 5
    app.reset_appearance()
    assert app.hue == 0 and app.pet_name == "Jarvis"


def test_settings_tabs_and_gameplay_paths_without_game_assets(app):
    app.open_settings_window()
    for tab, _vi, _en in app.settings_win.TABS:
        app.settings_win.select_tab(tab)
        app.root.update()
    app.settings_win.close()
    app.main_pet._trigger_dizzy()
    app.serve_drink(alcohol=False)
    app.enter_sleep_mode()
    app.wake_up_from_sleep()
    app.open_coin_toss()
    app.open_shot_roulette()
    app.drop_drink()
    app.root.update()
