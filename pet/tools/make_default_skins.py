"""Procedurally draw the original default skins, tray icon and minigame props.

Run:  python tools/make_default_skins.py
Everything is drawn from scratch with Pillow (supersampled, then downscaled).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

from PIL import Image, ImageDraw

PET_DIR = Path(__file__).resolve().parent.parent
SIZE = 240
SS = 4
TAU = math.tau
INK = (30, 32, 52, 255)
WHITE = (255, 255, 255, 255)
OUTLINE = 6.0

Color = Tuple[int, int, int, int]
Point = Tuple[float, float]


class Pen:
    """Thin wrapper over ImageDraw working in final-pixel coordinates."""

    def __init__(self) -> None:
        self.img = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, fill: Color, line: float = OUTLINE) -> None:
        if line > 0:
            self._oval(cx, cy, rx + line / 2, ry + line / 2, INK)
            rx, ry = rx - line / 2, ry - line / 2
        self._oval(cx, cy, rx, ry, fill)

    def _oval(self, cx: float, cy: float, rx: float, ry: float, fill: Color) -> None:
        box = [(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS]
        self.d.ellipse(box, fill=fill)

    def polygon(self, pts: Sequence[Point], fill: Color, line: float = OUTLINE) -> None:
        scaled = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(scaled, fill=fill)
        if line > 0:
            self.stroke(list(pts) + [pts[0], pts[1]], INK, line)

    def stroke(self, pts: Sequence[Point], color: Color, width: float) -> None:
        scaled = [(x * SS, y * SS) for x, y in pts]
        self.d.line(scaled, fill=color, width=int(width * SS), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self._oval(x, y, width / 2, width / 2, color)

    def outlined_stroke(self, pts: Sequence[Point], color: Color, width: float) -> None:
        self.stroke(pts, INK, width + OUTLINE)
        self.stroke(pts, color, width)

    def round_rect(self, cx: float, cy: float, w: float, h: float, r: float, fill: Color, line: float = OUTLINE) -> None:
        box = [(cx - w / 2) * SS, (cy - h / 2) * SS, (cx + w / 2) * SS, (cy + h / 2) * SS]
        self.d.rounded_rectangle(
            box, radius=r * SS, fill=fill, outline=INK if line > 0 else None, width=int(line * SS)
        )

    def finish(self) -> Image.Image:
        return self.img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


@dataclass
class Pose:
    """Per-frame animation parameters shared by every character."""

    dx: float = 0.0
    dy: float = 0.0
    squash: float = 0.0
    eyes: str = "open"
    mouth: str = "smile"
    look: Point = (0.0, 0.0)
    extra: str = ""
    t: float = 0.0


def wave(t: float, amp: float, cycles: float = 1.0) -> float:
    return math.sin(t * TAU * cycles) * amp


def pose_for(state: str, t: float) -> Pose:
    p = Pose(t=t, dy=wave(t, 4), squash=wave(t, 0.025))
    if state == "main" and 0.75 <= t < 0.84:
        p.eyes = "closed"
    elif state == "idle":
        p.look, p.dx = (wave(t, 6), 0.0), wave(t, 5)
    elif state == "click":
        jump = max(0.0, math.sin(t * TAU))
        p.dy, p.squash = -26 * jump, 0.16 * math.cos(t * TAU)
        p.eyes, p.mouth = "happy", "open"
    elif state == "happy":
        p.dy, p.squash = -16 * abs(math.sin(t * TAU)), wave(t, 0.08, 2)
        p.eyes, p.mouth, p.extra = "happy", "open", "sparkle"
    elif state == "sleep":
        p.dy, p.squash = wave(t, 2), 0.05 + wave(t, 0.035)
        p.eyes, p.mouth, p.extra = "closed", "flat", "zzz"
    elif state == "thinking":
        p.look, p.mouth, p.extra = (5.0 + wave(t, 2), -5.0), "flat", "dots"
    elif state == "working":
        p.dx, p.dy = wave(t, 2.5, 4), wave(t, 2, 2)
        p.eyes, p.mouth, p.look, p.extra = "focus", "flat", (0.0, 3.0), "gear"
    elif state == "listening":
        p.eyes, p.mouth, p.extra = "wide", "o", "waves"
    elif state == "error":
        p.dx, p.dy = wave(t, 5, 3), 0.0
        p.eyes, p.mouth, p.extra = "cross", "frown", "alert"
    return p


def draw_eye(pen: Pen, x: float, y: float, style: str, color: Color, look: Point, r: float) -> None:
    lx, ly = look
    if style == "closed":
        pen.stroke([(x - r, y), (x - r / 2, y + r * 0.45), (x + r / 2, y + r * 0.45), (x + r, y)], color, 5)
    elif style == "happy":
        pen.stroke([(x - r, y + r * 0.4), (x, y - r * 0.55), (x + r, y + r * 0.4)], color, 6)
    elif style == "cross":
        pen.stroke([(x - r * 0.7, y - r * 0.7), (x + r * 0.7, y + r * 0.7)], color, 5)
        pen.stroke([(x - r * 0.7, y + r * 0.7), (x + r * 0.7, y - r * 0.7)], color, 5)
    else:
        ry = {"open": r * 1.15, "wide": r * 1.4, "focus": r * 0.6}[style]
        rx = r * (1.0 if style == "wide" else 0.85)
        pen.ellipse(x + lx, y + ly, rx, ry, color, line=0)
        if color == INK:
            pen.ellipse(x + lx + rx * 0.3, y + ly - ry * 0.35, rx * 0.34, rx * 0.34, WHITE, line=0)


def draw_mouth(pen: Pen, x: float, y: float, style: str, color: Color) -> None:
    if style == "open":
        pen.polygon([(x - 11, y - 3), (x + 11, y - 3), (x + 6, y + 8), (x, y + 10), (x - 6, y + 8)], color, line=0)
    elif style == "o":
        pen.ellipse(x, y + 2, 6, 7, color, line=0)
    elif style == "flat":
        pen.stroke([(x - 8, y + 1), (x + 8, y + 1)], color, 5)
    elif style == "frown":
        pen.stroke([(x - 10, y + 6), (x - 4, y), (x + 4, y), (x + 10, y + 6)], color, 5)
    else:
        pen.stroke([(x - 10, y - 1), (x - 4, y + 4), (x + 4, y + 4), (x + 10, y - 1)], color, 5)


def star(cx: float, cy: float, r: float, inner: float, n: int, rot: float) -> List[Point]:
    pts = []
    for i in range(n * 2):
        rad = r if i % 2 == 0 else inner
        a = rot + i * math.pi / n
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def draw_extra(pen: Pen, p: Pose) -> None:
    t = p.t
    if p.extra == "sparkle":
        for i, (x, y) in enumerate(((34, 66), (206, 52), (196, 118))):
            r = 9 + 6 * math.sin((t + i / 3) * TAU)
            pen.polygon(star(x, y, r + 4, r * 0.4, 4, 0), (255, 214, 77, 255), line=3)
    elif p.extra == "zzz":
        for i in range(3):
            k = (t + i / 3) % 1.0
            x, y, s = 172 + 44 * k, 76 - 56 * k, 6 + 10 * k
            z = [(x - s, y - s), (x + s, y - s), (x - s, y + s), (x + s, y + s)]
            pen.outlined_stroke(z, (170, 190, 255, 255), 4)
    elif p.extra == "dots":
        for i, (x, y, r) in enumerate(((172, 58, 7), (192, 38, 9), (217, 22, 11))):
            lift = 4 * max(0.0, math.sin((t - i * 0.18) * TAU))
            pen.ellipse(x, y - lift, r, r, WHITE, line=4)
    elif p.extra == "gear":
        pen.polygon(star(202, 52, 25, 18, 8, t * TAU / 4), (255, 190, 70, 255), line=4)
        pen.ellipse(202, 52, 7, 7, WHITE, line=4)
    elif p.extra == "waves":
        k = 3 * math.sin(t * TAU * 2)
        for side in (-1, 1):
            for i in range(2):
                x = 120 + side * (92 + i * 17 + k)
                h = 16 + i * 10
                arc = [(x, 92 - h), (x + side * 8, 92), (x, 92 + h)]
                pen.outlined_stroke(arc, (110, 220, 255, 255), 4)
    elif p.extra == "alert":
        pen.round_rect(204, 44, 20, 44, 9, (255, 88, 96, 255), line=5)
        pen.ellipse(204, 84, 10, 10, (255, 88, 96, 255), line=5)


def body_box(p: Pose, w: float, h: float, bottom: float) -> Tuple[float, float, float, float]:
    """Centre and radii of a squashable body whose base sits at `bottom`."""
    rx, ry = w / 2 * (1 + p.squash), h / 2 * (1 - p.squash)
    return 120 + p.dx, bottom - ry + p.dy, rx, ry


def draw_jarvis(pen: Pen, p: Pose) -> None:
    cx, cy, rx, ry = body_box(p, 152, 144, 204)
    shell, trim, glow = (232, 240, 252, 255), (92, 122, 220, 255), (96, 240, 255, 255)
    flame = 14 + 5 * math.sin(p.t * TAU * 3)
    base = cy + ry - 4
    pen.polygon([(cx - 20, base), (cx + 20, base), (cx, base + flame + 12)], (110, 220, 255, 255), line=5)
    pen.outlined_stroke([(cx, cy - ry), (cx + p.dx, cy - ry - 24)], trim, 6)
    tip = (255, 96, 104, 255) if p.extra == "alert" else glow
    pen.ellipse(cx + p.dx, cy - ry - 30, 12, 12, tip, line=5)
    for side in (-1, 1):
        pen.round_rect(cx + side * rx, cy + 4, 28, 50, 13, trim)
    pen.ellipse(cx, cy, rx, ry, shell)
    pen.round_rect(cx, cy - 2, rx * 1.52, ry * 1.12, 34, (26, 32, 62, 255), line=5)
    for side in (-1, 1):
        draw_eye(pen, cx + side * 27, cy - 10, p.eyes, glow, p.look, 12)
    draw_mouth(pen, cx + p.look[0] * 0.5, cy + 20, p.mouth, glow)
    pen.stroke([(cx - 26, cy + ry - 17), (cx + 26, cy + ry - 17)], trim, 6)


def draw_miu(pen: Pen, p: Pose) -> None:
    cx, cy, rx, ry = body_box(p, 164, 132, 228)
    fur, cream, pink = (255, 172, 84, 255), (255, 236, 205, 255), (255, 128, 148, 255)
    swing = wave(p.t, 16)
    tail = [(cx + rx - 24, cy + ry - 22), (cx + rx + 14, cy + ry - 30), (cx + rx + 20, cy + 8),
            (cx + rx + 6 + swing, cy - 22)]
    pen.outlined_stroke(tail, fur, 18)
    droop = 14 if p.eyes in ("closed", "cross") else 0
    for side in (-1, 1):
        ear = [(cx + side * (rx - 6), cy - 14), (cx + side * (rx - 10), cy - ry - 26 + droop),
               (cx + side * 18, cy - ry + 8)]
        pen.polygon(ear, fur)
        inner = [(cx + side * (rx - 20), cy - 30), (cx + side * (rx - 20), cy - ry - 8 + droop),
                 (cx + side * 36, cy - ry + 8)]
        pen.polygon(inner, pink, line=0)
    pen.ellipse(cx, cy, rx, ry, fur)
    pen.ellipse(cx, cy + 24, rx * 0.56, ry * 0.5, cream, line=0)
    for k in (-18, 0, 18):
        pen.stroke([(cx + k, cy - ry + 8), (cx + k * 0.8, cy - ry + 24)], (226, 122, 52, 255), 8)
    for side in (-1, 1):
        draw_eye(pen, cx + side * 35, cy - 10, p.eyes, INK, p.look, 13)
        pen.ellipse(cx + side * 53, cy + 14, 11, 7, pink, line=0)
        for k in (0, 1):
            pen.stroke([(cx + side * 52, cy + 24 + k * 10), (cx + side * (rx + 8), cy + 20 + k * 15)], INK, 3)
        pen.ellipse(cx + side * 34, cy + ry - 5, 18, 11, cream, line=5)
    pen.polygon([(cx - 6, cy + 7), (cx + 6, cy + 7), (cx, cy + 14)], pink, line=0)
    draw_mouth(pen, cx, cy + 22, p.mouth, INK)


def ghost_outline(cx: float, cy: float, rx: float, ry: float, t: float) -> List[Point]:
    pts = [(cx + rx * math.cos(a), cy - 6 + (ry - 6) * math.sin(a) * 1.08)
           for a in (math.pi + math.pi * i / 40 for i in range(41))]
    base = cy + ry - 12
    for i in range(61):
        k = i / 60
        x = cx + rx - 2 * rx * k
        pts.append((x, base + 11 * abs(math.sin(k * math.pi * 3 + t * TAU))))
    return pts


def draw_boo(pen: Pen, p: Pose) -> None:
    cx, cy, rx, ry = body_box(p, 140, 160, 218)
    body, shade, pink = (168, 242, 214, 255), (105, 204, 184, 255), (255, 144, 170, 255)
    lift = -22 if p.eyes == "happy" else wave(p.t, 7)
    for side in (-1, 1):
        arm = [(cx + side * (rx - 10), cy + 14), (cx + side * (rx + 20), cy + 14 + lift)]
        pen.outlined_stroke(arm, body, 20)
    pen.polygon(ghost_outline(cx, cy, rx, ry, p.t), body)
    pen.ellipse(cx - rx * 0.46, cy - ry * 0.56, 15, 10, WHITE, line=0)
    pen.stroke([(cx + rx * 0.68, cy - 10), (cx + rx * 0.74, cy + 34)], shade, 9)
    for side in (-1, 1):
        draw_eye(pen, cx + side * 27, cy - 16, p.eyes, INK, p.look, 13)
        pen.ellipse(cx + side * 45, cy + 9, 12, 7, pink, line=0)
    draw_mouth(pen, cx, cy + 13, p.mouth, INK)


CHARACTERS: Dict[str, Tuple[str, Callable[[Pen, Pose], None]]] = {
    "jarvis": ("Jarvis", draw_jarvis),
    "miu": ("Miu", draw_miu),
    "boo": ("Boo", draw_boo),
}
# state -> (frame count, ms per frame)
STATES: Dict[str, Tuple[int, int]] = {
    "main": (16, 110), "idle": (16, 100), "click": (10, 60), "happy": (12, 70),
    "sleep": (12, 180), "thinking": (12, 110), "working": (12, 70),
    "listening": (10, 90), "error": (10, 80),
}


def render(draw: Callable[[Pen, Pose], None], state: str) -> List[Image.Image]:
    count, _ms = STATES[state]
    frames = []
    for i in range(count):
        pose = pose_for(state, i / count)
        pen = Pen()
        draw(pen, pose)
        draw_extra(pen, pose)
        frames.append(pen.finish())
    return frames


def manifest(skin_id: str, name: str) -> Dict:
    f = {s: f"{s}.webp" for s in STATES}
    states = {k: f[k] for k in ("thinking", "working", "listening", "error")}
    states["done"] = f["happy"]
    return {
        "id": skin_id, "name": name, "author": "Jarvis Pet", "license": "MIT", "main": f["main"],
        "clips": {
            "hover": [f["idle"]], "click": [f["click"], f["happy"]],
            "idle": [f["idle"], f["happy"]], "sleep": f["sleep"], "cheers": f["happy"],
            "states": states,
        },
    }


def write_skin(skin_id: str, root: Path = PET_DIR / "skins") -> None:
    name, draw = CHARACTERS[skin_id]
    out = root / skin_id
    out.mkdir(parents=True, exist_ok=True)
    for state, (_count, ms) in STATES.items():
        frames = render(draw, state)
        frames[0].save(out / f"{state}.webp", save_all=True, append_images=frames[1:], duration=ms,
                       loop=0, quality=80, alpha_quality=90, method=6)
    text = json.dumps(manifest(skin_id, name), indent=2)
    (out / "skin.json").write_text(text + "\n", encoding="utf-8")


def cup(fill_level: float, mystery: bool = False) -> Image.Image:
    """A juice glass prop (mystery = lidded cup with a question mark)."""
    pen = Pen()
    pen.polygon([(62, 40), (178, 40), (160, 220), (80, 220)], (222, 244, 255, 255), line=10)
    if mystery:
        pen.polygon([(62, 40), (178, 40), (160, 220), (80, 220)], (132, 116, 230, 255), line=10)
        pen.outlined_stroke([(98, 98), (104, 78), (130, 74), (144, 92), (138, 112), (120, 126), (120, 146)], WHITE, 12)
        pen.ellipse(120, 178, 11, 11, WHITE, line=4)
        pen.round_rect(120, 40, 132, 26, 12, (90, 78, 190, 255), line=8)
    else:
        top = 212 - 150 * fill_level
        half = 40 + 14 * fill_level
        pen.polygon([(120 - half, top), (120 + half, top), (154, 212), (86, 212)], (255, 164, 52, 255), line=0)
        pen.stroke([(88, 60), (98, 190)], WHITE, 9)
    return pen.finish().crop((48, 16, 192, 232))


def write_props(root: Path = PET_DIR) -> None:
    assets = root / "assets"
    assets.mkdir(exist_ok=True)
    cup(0.9).save(assets / "shot_full.png")
    cup(0.25).save(assets / "shot_low.png")
    cup(0.0, mystery=True).save(assets / "shot_mystery.png")
    icon = render(draw_jarvis, "main")[0]
    icon = icon.crop(icon.getbbox()).resize((64, 64), Image.Resampling.LANCZOS)
    icon.save(root / "tray.ico", format="ICO", sizes=[(64, 64), (32, 32), (16, 16)])


def main() -> None:
    for skin_id in CHARACTERS:
        write_skin(skin_id)
    write_props()


if __name__ == "__main__":
    main()
