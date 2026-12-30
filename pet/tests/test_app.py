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


def _click(app):
    pet = app.main_pet
    pet.drag_moved = False
    pet.on_release(None)


def test_click_opens_chat_and_double_click_listens(app, monkeypatch):
    import app_link

    calls = []
    monkeypatch.setattr(app_link, "open_chat", lambda _dir, box, listen: calls.append((box, listen)) or True)
    _click(app)
    _click(app)
    app._last_chat_click = 0.0
    _click(app)
    pet = app.main_pet
    box = (round(pet.x), round(pet.y), pet.pet_w, pet.pet_h)
    assert [listen for _box, listen in calls] == [False, True, False] and calls[0][0] == box
    app.chat_click_var.set(False)
    app.toggle_chat_on_click()
    _click(app)
    assert len(calls) == 3 and app.appearance_config()["chat_on_click"] is False


def test_missing_app_is_said_not_silent(app, monkeypatch):
    import app_link

    monkeypatch.setattr(app_link, "open_chat", lambda *_a: False)
    said = []
    monkeypatch.setattr(app.main_pet, "say_text", lambda text, force=False: said.append(text))
    app.open_chat()
    assert said


def test_find_app_accepts_only_the_jarvis_program(tmp_path):
    import app_link

    assert app_link.find_app(tmp_path, tmp_path) is None
    release = tmp_path / "app/desktop/src-tauri/target/release"
    release.mkdir(parents=True)
    built = release / "jarvis-desktop.exe"
    built.touch()
    other = tmp_path / "evil.exe"
    other.touch()
    for info in ("", "[]", "{}", '{"exe": 5}', json.dumps({"exe": str(other)}), '{"exe": "C:/gone/Jarvis.exe"}'):
        (tmp_path / "app.json").write_text(info, encoding="utf-8")
        assert app_link.find_app(tmp_path, tmp_path) == built, info
    last = tmp_path / "Jarvis.exe"
    last.touch()
    (tmp_path / "app.json").write_text(json.dumps({"exe": str(last)}), encoding="utf-8")
    assert app_link.find_app(tmp_path, tmp_path) == last


def test_settings_can_preview_import_and_delete_pets(app, tmp_path):
    from PIL import Image

    import control

    run = lambda op, **args: control.execute(app, {"op": op, **args})
    for skin in run("skins")["skins"]:
        reply = run("preview", id=skin["id"])
        assert reply["image"].startswith("data:image/png;base64,") and len(json.dumps(reply)) < control.MAX_LINE
        assert skin["builtin"]
    assert not run("preview", id="nope")["ok"] and not run("delete_skin", id="jarvis")["ok"]
    source = tmp_path / "Mèo.png"
    Image.effect_noise((900, 900), 90).convert("RGB").save(source)
    added = run("import_skin", path=str(source))
    assert added["ok"] and app.skin_id == added["id"]
    assert len(json.dumps(run("preview", id=added["id"]))) < control.MAX_LINE
    assert run("delete_skin", id=added["id"])["ok"] and app.skin_id == "jarvis"
    assert not run("import_skin", path=str(tmp_path / "missing.png"))["ok"]
