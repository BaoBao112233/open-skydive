import ast
import json
import os
import subprocess
import sys
import time

import pytest
from PIL import Image

import i18n
import locales
import skins
import sound_fx
import stats_ui
import win_utils
from conftest import PET_DIR
from test_app import app  # noqa: F401  (fixture)
from test_skins import make_image, make_skin

SOURCES = [p for p in PET_DIR.glob("*.py")]


def test_second_instance_exits_cleanly_without_touching_files(tmp_path):
    lock = win_utils.acquire_instance_lock(str(tmp_path))
    assert lock and win_utils.acquire_instance_lock(str(tmp_path)) is None
    env = {**os.environ, "JARVIS_ONE_HOME": str(tmp_path)}
    run = subprocess.run([sys.executable, str(PET_DIR / "taskbar_roomba.py"), "--smoke", "5"],
                         env=env, capture_output=True, timeout=30)
    assert run.returncode == 0
    assert not (tmp_path / "pet.json").exists() and not (tmp_path / "pet").exists()


@pytest.mark.parametrize("state,limit", [("listening", 60), ("thinking", 300), ("working", 300)])
def test_stuck_states_fall_back_to_idle_and_refresh_extends(app, state, limit):
    app.set_state(state)
    assert app._state_until - time.monotonic() == pytest.approx(limit, abs=2)
    app._state_until = time.monotonic() + 1
    app.set_state(state)
    assert app._state_until - time.monotonic() > limit - 2
    app._state_until = time.monotonic() - 1
    app.tick_assistant_state()
    assert app.assistant_state == "idle"


def test_packed_import_copies_only_referenced_files(tmp_path, monkeypatch):
    make_image(tmp_path / "packed" / "extra" / "a.png")
    source = make_skin(tmp_path, "packed", clips={"hover": ["extra/a.png"]}, scale=1.5)
    (source / "huge.bin").write_bytes(b"0" * 4096)
    monkeypatch.setattr(skins.shutil, "copytree", lambda *a, **k: pytest.fail("copytree used"))
    skin = skins.import_skin(source, tmp_path / "user")
    assert skin.scale == 1.5 and skin.hover[0].name == "a.png"
    assert not list((tmp_path / "user").rglob("*.bin"))
    monkeypatch.setattr(skins, "MAX_SKIN_BYTES", 10)
    with pytest.raises(skins.SkinError, match="size limit"):
        skins.import_skin(source, tmp_path / "user2")


def test_scan_and_pixel_limits(tmp_path, monkeypatch):
    for i in range(6):
        (tmp_path / "many" / f"{i}.txt").parent.mkdir(exist_ok=True)
        (tmp_path / "many" / f"{i}.txt").write_text("x")
    monkeypatch.setattr(skins, "MAX_SCAN_ENTRIES", 5)
    with pytest.raises(skins.SkinError, match="too many files"):
        skins.import_skin(tmp_path / "many", tmp_path / "user")
    assert skins.MAX_TOTAL_PIXELS <= 32_000_000


def test_tall_frames_are_downscaled_on_load(tmp_path):
    import taskbar_roomba

    Image.new("RGBA", (500, 1000), (1, 200, 1, 255)).save(tmp_path / "tall.png")
    frames, _ = taskbar_roomba.load_animation_frames(str(tmp_path / "tall.png"))
    assert frames[0].size == (200, skins.MAX_FRAME_HEIGHT)


def test_no_leftover_names_from_the_original_game():
    banned = ["puk" + "e", "godd" + "ess", "darl" + "ing", "refl" + "ux", "trào " + "ngược", "delir" + "ium",
              "type" + "c_", "batt" + "le_", "over" + "kill", "shot " + "trick", "fem" + "me", "sou" + "le"]
    for path in PET_DIR.rglob("*"):
        if path.suffix in (".py", ".json", ".md", ".bat") and "__pycache__" not in path.parts:
            low = path.read_text(encoding="utf-8", errors="ignore").lower()
            assert not [w for w in banned if w in low], path.name


def _pairs():
    """Every literal (vi, en) pair passed to t(), _t() or locales.text()."""
    for path in SOURCES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "attr", getattr(node.func, "id", None))
            args = node.args[1:] if name == "text" else node.args
            if name in ("t", "_t", "text") and len(args) >= 2:
                if all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in args[:2]):
                    yield args[0].value, args[1].value


def test_every_interface_text_is_translated_to_all_languages():
    english = {en for _vi, en in _pairs()}
    for row in stats_ui.ACHIEVEMENTS:
        english |= {row[3], row[5]}
    assert len(english) > 150
    assert not english - set(locales.TABLE)
    assert all(set(row) | {"vi", "en"} == set(i18n.LANGS) and all(row.values()) for row in locales.TABLE.values())


def test_text_falls_back_to_english():
    assert locales.text("vi", "Đóng", "Close") == "Đóng"
    assert locales.text("de", "Đóng", "Close") == "Schließen"
    assert locales.text("ja", "Mới", "Untranslated {0}", 3) == "Untranslated 3"
    stats = dict(stats_ui.DEFAULT_STATS, roulette_wins=10)
    titles = [t for _i, _c, t in stats_ui.check_new_unlocks(stats, [], "fr")]
    assert "Maître de la roulette" in titles


def test_sound_bank_uses_user_file_or_chime(tmp_path):
    bank = sound_fx.SoundBank(str(tmp_path), "bonk", "chime")
    assert bank.pick("click") == "bonk" and bank.pick("corner") == "chime"
    (tmp_path / "sfx").mkdir()
    (tmp_path / "sfx" / "click.wav").write_bytes(b"")
    assert bank.pick("click").endswith("click.wav")
    bank.play("click", play_audio=False)


def test_achievements_tab_and_games_render_in_every_language(app):
    app.open_settings_window(tab="achievements")
    for lang in i18n.LANGS:
        app.set_language(lang)
        app.root.update()
        for tab, _vi, _en in app.settings_win.TABS:
            app.settings_win.select_tab(tab)
        app.settings_win.close()
        app.open_coin_toss()
        app.coin_win.close()
        app.open_settings_window(tab="achievements")
    app.record_stat("clicks", 100)
