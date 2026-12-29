import json

import pytest
from PIL import Image

import skins
from conftest import PET_DIR

BUILTIN = PET_DIR / "skins"


def make_image(path, color=(200, 40, 40, 255)):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), color).save(path)


def make_skin(base, skin_id="demo", **manifest):
    folder = base / skin_id
    make_image(folder / "main.png")
    data = {"id": skin_id, "name": "Demo", "main": "main.png", **manifest}
    (folder / "skin.json").write_text(json.dumps(data), encoding="utf-8")
    return folder


def test_builtin_skins_are_complete_and_small(tmp_path):
    found = skins.discover(BUILTIN, tmp_path)
    assert {"jarvis", "miu", "boo"} <= set(found)
    for skin in found.values():
        assert skin.builtin and skin.license == "MIT" and skin.sleep and skin.cheers
        assert set(skin.states) == set(skins.STATE_NAMES)
    assert sum(p.stat().st_size for p in BUILTIN.rglob("*") if p.is_file()) < 3 * 1024 * 1024


def test_data_dir_env_override(tmp_path):
    assert skins.data_dir({"JARVIS_ONE_HOME": str(tmp_path)}) == tmp_path
    assert skins.data_dir({"LOCALAPPDATA": str(tmp_path)}) == tmp_path / "JarvisOne"


@pytest.mark.parametrize("bad", ["../main.png", "C:/x.png", "/etc/x.png", "\\\\host\\x.png", "main.exe", 5])
def test_unsafe_asset_paths_rejected(tmp_path, bad):
    make_image(tmp_path / "main.png")
    folder = make_skin(tmp_path, main=bad)
    with pytest.raises(skins.SkinError):
        skins.load_skin(folder)


def test_limits_and_id_checks(tmp_path, monkeypatch):
    folder = make_skin(tmp_path, clips={"hover": ["main.png"] * (skins.MAX_CLIPS + 1)})
    with pytest.raises(skins.SkinError):
        skins.load_skin(folder)
    with pytest.raises(skins.SkinError):
        skins.load_skin(make_skin(tmp_path, "other", id="jarvis"))
    big = make_skin(tmp_path, "big", name="x" * skins.MAX_JSON_BYTES)
    with pytest.raises(skins.SkinError):
        skins.load_skin(big)
    monkeypatch.setattr(skins, "MAX_FILE_BYTES", 10)
    with pytest.raises(skins.SkinError):
        skins.load_skin(make_skin(tmp_path, "heavy"))
    assert skins.discover(tmp_path, tmp_path / "none") == {}


def test_import_single_file_and_delete(tmp_path):
    make_image(tmp_path / "My Cat.png")
    user = tmp_path / "user"
    skin = skins.import_skin(tmp_path / "My Cat.png", user, reserved=["my-cat"])
    assert skin.id == "my-cat-2" and not skin.builtin and skin.hover
    assert skins.delete_skin(skin.id, user)
    assert not skins.delete_skin(skin.id, user)
    assert not skins.delete_skin("..", user)


def test_import_folder_guesses_clip_roles(tmp_path):
    source = tmp_path / "art"
    for name in ("hero_pet.png", "hover/wave.png", "lib/x_Cheers.png", "lib/sleep.png", "lib/thinking.png"):
        make_image(source / name)
    (source / "notes.txt").write_text("ignored")
    skin = skins.import_skin(source, tmp_path / "user")
    assert skin.main.name == "000.png"
    assert len(skin.hover) == 1 and len(skin.click) == 1
    assert skin.sleep and skin.cheers and "thinking" in skin.states


def test_import_folder_with_manifest_and_bad_sources(tmp_path):
    source = make_skin(tmp_path, "packed", clips={"hover": ["main.png"]})
    skin = skins.import_skin(source, tmp_path / "user", name="Renamed")
    assert skin.id == "renamed" and skin.name == "Renamed"
    escape = make_skin(tmp_path, "evil", main="../packed/main.png")
    (tmp_path / "empty").mkdir()
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "fake.png").write_text("not an image")
    for bad in (escape, tmp_path / "empty", tmp_path / "a.txt", tmp_path / "fake.png", tmp_path / "gone"):
        with pytest.raises(skins.SkinError):
            skins.import_skin(bad, tmp_path / "user")
    assert [p.name for p in (tmp_path / "user").iterdir()] == ["renamed"]


def test_adjust_colors_rotates_hue_and_keeps_alpha():
    img = Image.new("RGBA", (2, 2), (255, 0, 0, 128))
    assert skins.adjust_colors(img) is img
    r, g, b, a = skins.adjust_colors(img, hue=120).getpixel((0, 0))
    assert g > 200 and r < 40 and a == 128
    r, g, b, _ = skins.adjust_colors(img, saturation=0).getpixel((0, 0))
    assert r == g == b
