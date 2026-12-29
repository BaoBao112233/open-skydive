import json
import re

import i18n
from conftest import PET_DIR

QUOTES = json.loads((PET_DIR / "quotes.json").read_text(encoding="utf-8"))


def test_menu_and_appearance_strings_cover_all_languages():
    assert len(i18n.LANGS) == 8 and set(i18n.LANG_NAMES) == set(i18n.LANGS)
    for key, row in i18n.STRINGS.items():
        assert all(row.get(lang) for lang in i18n.LANGS), key


def test_every_used_key_exists():
    source = "".join((PET_DIR / f).read_text(encoding="utf-8") for f in
                     ("taskbar_roomba.py", "appearance_ui.py", "fx_overlay.py", "settings_ui.py", "pet_features.py"))
    used = re.findall(r'(?:i18n\.tr\(|cmd\(self\.menu, |check\(|item\(CMD_\w+, )"(\w+)"', source)
    assert used and set(used) <= set(i18n.STRINGS)


def test_quotes_complete_and_fallback():
    for name, lines in QUOTES.items():
        assert lines and all(line.get(lang) for line in lines for lang in i18n.LANGS), name
    required = {"click", "corner", "win", "lose", "break", "drink_drop", "ambush", "bye", "tod_morning"}
    assert required <= set(QUOTES)
    assert i18n.tr("quit", "xx") == "Quit"
