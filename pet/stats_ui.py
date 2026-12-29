"""Lifetime stats and achievements (shown in the settings window)."""

from __future__ import annotations

from typing import Dict, List, Tuple

import locales

DEFAULT_STATS: Dict[str, int] = {
    "clicks": 0,
    "throws": 0,
    "shakes": 0,
    "dvd_corners": 0,
    "pomo_done": 0,
    "roulette_wins": 0,
    "drinks_served": 0,
}

# (id, icon, title_vi, title_en, desc_vi, desc_en, stat_key, target)
ACHIEVEMENTS: List[Tuple[str, str, str, str, str, str, str, int]] = [
    ("first_toss", "🚀", "Cú Ném Đầu Tiên", "First Toss", "Quăng pet lần đầu", "Throw the pet once", "throws", 1),
    ("orbital_yeet", "☄️", "Phóng Lên Quỹ Đạo", "Into Orbit", "Quăng pet 25 lần", "Throw the pet 25 times", "throws", 25),
    ("shake_bake", "🌀", "Lắc Tới Bến", "Shaken Up", "Lắc cho chóng mặt lần đầu", "Make the pet dizzy once", "shakes", 1),
    ("spin_cycle", "😵", "Vòng Xoáy", "Spin Cycle", "Lắc cho chóng mặt 10 lần", "Make the pet dizzy 10 times", "shakes", 10),
    ("corner_snipe", "✨", "Đập Góc Hoàn Hảo", "Perfect Corner", "Đập góc màn hình ở chế độ DVD", "Hit a screen corner in DVD mode", "dvd_corners", 1),
    ("lucky_sip", "🥤", "Ngụm May Mắn", "Lucky Sip", "Thắng đoán ly 3 lần", "Win Glass Roulette 3 times", "roulette_wins", 3),
    ("roulette_master", "👑", "Bậc Thầy Đoán Ly", "Roulette Master", "Thắng đoán ly 10 lần", "Win Glass Roulette 10 times", "roulette_wins", 10),
    ("focus_session", "⏱️", "Tập Trung Cao Độ", "Deep Focus", "Hoàn thành 1 phiên Pomodoro", "Finish one Pomodoro session", "pomo_done", 1),
    ("lightweight", "🧃", "Khát Nước", "Thirsty", "Mời nước 5 lần", "Serve 5 drinks", "drinks_served", 5),
    ("bottoms_up", "🔥", "Uống Không Ngừng", "Bottoms Up", "Mời nước 25 lần", "Serve 25 drinks", "drinks_served", 25),
    ("poke_master", "👆", "Thích Chọc Ghẹo", "Poke Master", "Click chọc pet 50 lần", "Poke the pet 50 times", "clicks", 50),
]


def normalize_stats(raw: object) -> Dict[str, int]:
    out = dict(DEFAULT_STATS)
    if isinstance(raw, dict):
        for k in out:
            v = raw.get(k, 0)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k] = max(0, int(v))
    return out


def check_new_unlocks(
    stats: Dict[str, int], unlocked: List[str], lang: str = "en"
) -> List[Tuple[str, str, str]]:
    """Return newly unlocked [(id, icon, title)] and append their IDs to unlocked."""
    have = set(unlocked)
    newly: List[Tuple[str, str, str]] = []
    for aid, icon, title_vi, title_en, _vi, _en, key, target in ACHIEVEMENTS:
        if aid not in have and stats.get(key, 0) >= target:
            unlocked.append(aid)
            have.add(aid)
            newly.append((aid, icon, locales.text(lang, title_vi, title_en)))
    return newly
