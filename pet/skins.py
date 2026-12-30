"""Skin discovery, validation, import and colour adjustment (no Tk, unit-testable)."""

from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

from PIL import Image

STATE_NAMES = ("thinking", "working", "listening", "done", "error")
IMAGE_EXTS = (".png", ".gif", ".webp")
ID_RE = re.compile(r"^[a-z0-9_-]{1,40}$")
MAX_JSON_BYTES = 64 * 1024
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_SKIN_BYTES = 300 * 1024 * 1024
MAX_DIMENSION = 2048
MAX_TOTAL_PIXELS = 32_000_000
MAX_FRAME_HEIGHT = 400
MAX_CLIPS = 64
MAX_IMPORT_FILES = 200
MAX_SCAN_ENTRIES = 5000
MAX_DEPTH = 3


class SkinError(ValueError):
    """A skin or an import source failed validation."""


@dataclass(frozen=True)
class Skin:
    id: str
    name: str
    author: str
    license: str
    root: Path
    main: Path
    hover: Tuple[Path, ...] = ()
    click: Tuple[Path, ...] = ()
    idle: Tuple[Path, ...] = ()
    sleep: Path | None = None
    cheers: Path | None = None
    states: Mapping[str, Path] = field(default_factory=dict)
    scale: float = 1.0
    builtin: bool = False


def data_dir(env: Mapping[str, str] | None = None) -> Path:
    """Shared JarvisOne data directory; JARVIS_ONE_HOME overrides it."""
    env = os.environ if env is None else env
    override = env.get("JARVIS_ONE_HOME")
    if override:
        return Path(override)
    local = env.get("LOCALAPPDATA")
    return (Path(local) if local else Path.home() / "AppData" / "Local") / "JarvisOne"


def _asset(root: Path, value: Any) -> Path:
    """Resolve a manifest path, refusing anything outside the skin folder."""
    if not isinstance(value, str) or not value or len(value) > 200:
        raise SkinError("asset path must be a non-empty string")
    if "\0" in value or ":" in value or value.startswith(("/", "\\")):
        raise SkinError(f"asset path must be relative: {value!r}")
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise SkinError(f"asset path leaves the skin folder: {value!r}")
    if path.suffix.lower() not in IMAGE_EXTS:
        raise SkinError(f"unsupported file type: {value!r}")
    check_image(path)
    return path


def check_image(path: Path) -> None:
    """Reject missing, oversized or undecodable images before they are loaded."""
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            raise SkinError(f"file too large: {path.name}")
        with Image.open(path) as img:
            if img.format not in ("PNG", "GIF", "WEBP"):
                raise SkinError(f"not a PNG/GIF/WebP image: {path.name}")
            w, h = img.size
            frames = getattr(img, "n_frames", 1)
    except SkinError:
        raise
    except Exception as exc:
        raise SkinError(f"unreadable image: {path.name}") from exc
    if max(w, h) > MAX_DIMENSION or w * h * frames > MAX_TOTAL_PIXELS:
        raise SkinError(f"image too big: {path.name}")


def _clips(root: Path, value: Any) -> Tuple[Path, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or len(value) > MAX_CLIPS:
        raise SkinError("clip list is invalid")
    return tuple(_asset(root, v) for v in value)


def _text(value: Any, default: str) -> str:
    if not isinstance(value, str):
        return default
    clean = "".join(c for c in value if c.isprintable()).strip()
    return clean[:40] or default


def _read_manifest(folder: Path) -> Dict[str, Any]:
    path = folder / "skin.json"
    try:
        if path.stat().st_size > MAX_JSON_BYTES:
            raise SkinError("skin.json too large")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except SkinError:
        raise
    except (OSError, ValueError, RecursionError) as exc:
        raise SkinError(f"cannot read skin.json: {exc}") from exc
    if not isinstance(data, dict):
        raise SkinError("skin.json must be an object")
    return data


def load_skin(folder: Path, builtin: bool = False) -> Skin:
    """Load and validate one skin folder."""
    root = Path(folder).resolve()
    data = _read_manifest(root)
    if data.get("id") != root.name.lower():
        raise SkinError("id must match the folder name")
    return _parse_skin(root, data, builtin)


def _parse_skin(root: Path, data: Mapping[str, Any], builtin: bool = False) -> Skin:
    """Validate a manifest against the folder its paths are relative to."""
    skin_id = data.get("id")
    if not isinstance(skin_id, str) or not ID_RE.match(skin_id):
        raise SkinError("id must use only [a-z0-9_-]")
    clips = data.get("clips") or {}
    if not isinstance(clips, dict):
        raise SkinError("clips must be an object")
    states = clips.get("states") or {}
    if not isinstance(states, dict):
        raise SkinError("states must be an object")
    scale = data.get("scale", 1.0)
    if not isinstance(scale, (int, float)) or not 0.5 <= scale <= 2.0:
        raise SkinError("scale must be between 0.5 and 2")
    return Skin(
        id=skin_id, name=_text(data.get("name"), skin_id), author=_text(data.get("author"), "?"),
        license=_text(data.get("license"), "?"), root=root, main=_asset(root, data.get("main")),
        hover=_clips(root, clips.get("hover")), click=_clips(root, clips.get("click")),
        idle=_clips(root, clips.get("idle")),
        sleep=_asset(root, clips["sleep"]) if clips.get("sleep") else None,
        cheers=_asset(root, clips["cheers"]) if clips.get("cheers") else None,
        states={k: _asset(root, states[k]) for k in STATE_NAMES if states.get(k)},
        scale=float(scale), builtin=builtin,
    )


def discover(builtin_dir: Path, user_dir: Path) -> Dict[str, Skin]:
    """All valid skins by id; broken folders are skipped, builtins win on clashes."""
    found: Dict[str, Skin] = {}
    for base, builtin in ((Path(builtin_dir), True), (Path(user_dir), False)):
        if not base.is_dir():
            continue
        for folder in sorted(base.iterdir()):
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            try:
                skin = load_skin(folder, builtin=builtin)
            except (SkinError, OSError):
                continue
            found.setdefault(skin.id, skin)
    return found


def _slug(name: str, taken: Iterable[str]) -> str:
    base = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-_")[:32] or "skin"
    taken = set(taken)
    candidate, n = base, 2
    while candidate in taken:
        candidate, n = f"{base}-{n}", n + 1
    return candidate


def _collect(folder: Path) -> List[Path]:
    root = folder.resolve()
    found: List[Path] = []
    scanned = 0
    for current, dirs, files in os.walk(root):
        depth = len(Path(current).relative_to(root).parts)
        dirs[:] = sorted(d for d in dirs if depth < MAX_DEPTH and not d.startswith("."))
        scanned += len(dirs) + len(files)
        if scanned > MAX_SCAN_ENTRIES:
            raise SkinError("folder has too many files to import")
        for name in sorted(files):
            path = Path(current) / name
            if path.suffix.lower() in IMAGE_EXTS and path.resolve().is_relative_to(root):
                found.append(path)
            if len(found) >= MAX_IMPORT_FILES:
                return found
    return found


_BUCKETS: Sequence[Tuple[str, Tuple[str, ...]]] = (
    ("sleep", ("sleep", "_close")),
    ("thinking", ("think",)),
    ("working", ("work",)),
    ("listening", ("listen",)),
    ("done", ("done",)),
    ("error", ("error",)),
    ("click", ("click", "cheers", "victory", "result", "bow", "shuffle", "happy")),
    ("idle", ("idle", "drink")),
)


def _bucket(stem: str) -> str:
    low = stem.lower()
    return next((b for b, keys in _BUCKETS if any(k in low for k in keys)), "hover")


def _pick_main(files: Sequence[Path], root: Path) -> Path:
    for test in (
        lambda p: p.stem.lower() == "main",
        lambda p: p.parent == root and any(k in p.stem.lower() for k in ("pet", "main")),
        lambda p: any(k in p.stem.lower() for k in ("standby", "idle")),
    ):
        for path in files:
            if test(path):
                return path
    return files[0]


def _guess_clips(main: str, named: Sequence[Tuple[str, str]]) -> Dict[str, Any]:
    """Build the manifest clip table from (original stem, stored file name) pairs."""
    lists: Dict[str, List[str]] = {"hover": [], "click": [], "idle": []}
    single: Dict[str, str] = {}
    for stem, stored in named:
        bucket = _bucket(stem)
        if bucket in lists:
            if len(lists[bucket]) < MAX_CLIPS:
                lists[bucket].append(stored)
        else:
            single.setdefault(bucket, stored)
    states = {k: v for k, v in single.items() if k in STATE_NAMES}
    out: Dict[str, Any] = {**lists, "states": states}
    out["cheers"] = next((s for t, s in named if "cheers" in t.lower() or "happy" in t.lower()), main)
    if "sleep" in single:
        out["sleep"] = single["sleep"]
    return out


def _copy_checked(files: Sequence[Path], dest: Path) -> List[Tuple[Path, str]]:
    copied: List[Tuple[Path, str]] = []
    total = 0
    for i, src in enumerate(files):
        try:
            check_image(src)
        except SkinError:
            continue
        total += src.stat().st_size
        if total > MAX_SKIN_BYTES:
            raise SkinError("import is larger than the skin size limit")
        stored = f"{i:03d}{src.suffix.lower()}"
        shutil.copyfile(src, dest / stored)
        copied.append((src, stored))
    if not copied:
        raise SkinError("no usable PNG/GIF/WebP image found")
    return copied


def _write_manifest(folder: Path, data: Mapping[str, Any]) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    (folder / "skin.json").write_text(text, encoding="utf-8")


def _stage_folder(source: Path, dest: Path, skin_id: str, name: str) -> None:
    """Fill `dest` from a folder, honouring the source's own skin.json if present."""
    if (source / "skin.json").is_file():
        _stage_packed(source.resolve(), dest, skin_id, name)
        return
    files = _collect(source)
    if not files:
        raise SkinError("folder has no PNG/GIF/WebP images")
    main = _pick_main(files, source.resolve())
    copied = _copy_checked([main, *[f for f in files if f != main]], dest)
    named = [(src.stem, stored) for src, stored in copied]
    rest = named[1:] or named
    _write_manifest(dest, _manifest(skin_id, name, named[0][1], _guess_clips(named[0][1], rest)))


def _stage_packed(root: Path, dest: Path, skin_id: str, name: str) -> None:
    """Copy only the files a source skin.json references, within the total size limit."""
    data = _read_manifest(root)
    skin = _parse_skin(root, data)
    refs = [skin.main, *skin.hover, *skin.click, *skin.idle, *skin.states.values()]
    refs = set(refs + [p for p in (skin.sleep, skin.cheers) if p])
    if sum(p.stat().st_size for p in refs) > MAX_SKIN_BYTES:
        raise SkinError("import is larger than the skin size limit")
    for path in refs:
        target = dest / path.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)

    def rel(path: Path | None) -> str | None:
        return path.relative_to(root).as_posix() if path else None

    clips = {"hover": [rel(p) for p in skin.hover], "click": [rel(p) for p in skin.click],
             "idle": [rel(p) for p in skin.idle], "sleep": rel(skin.sleep),
             "cheers": rel(skin.cheers), "states": {k: rel(v) for k, v in skin.states.items()}}
    manifest = _manifest(skin_id, name, rel(skin.main), clips)
    manifest.update(author=skin.author, license=skin.license, scale=skin.scale)
    _write_manifest(dest, manifest)


def _manifest(skin_id: str, name: str, main: str, clips: Mapping[str, Any]) -> Dict[str, Any]:
    return {"id": skin_id, "name": name, "author": "user", "license": "private",
            "main": main, "clips": dict(clips)}


def import_skin(
    source: Path, user_dir: Path, name: str | None = None, reserved: Iterable[str] = ()
) -> Skin:
    """Copy an image file or a folder into a new user skin."""
    source = Path(source)
    user_dir = Path(user_dir)
    if not source.exists():
        raise SkinError("source does not exist")
    label = _text(name or source.stem, "skin")
    user_dir.mkdir(parents=True, exist_ok=True)
    skin_id = _slug(label, [*reserved, *(p.name.lower() for p in user_dir.iterdir())])
    with tempfile.TemporaryDirectory(dir=user_dir, prefix=".import-") as tmp:
        stage = Path(tmp) / skin_id
        stage.mkdir()
        if source.is_dir():
            _stage_folder(source, stage, skin_id, label)
        else:
            _stage_file(source, stage, skin_id, label)
        load_skin(stage)
        stage.rename(user_dir / skin_id)
    return load_skin(user_dir / skin_id)


def _stage_file(source: Path, dest: Path, skin_id: str, name: str) -> None:
    if source.suffix.lower() not in IMAGE_EXTS:
        raise SkinError("only PNG, GIF or WebP files can be imported")
    check_image(source)
    stored = f"main{source.suffix.lower()}"
    shutil.copyfile(source, dest / stored)
    clips = {"hover": [stored], "click": [stored], "idle": []}
    _write_manifest(dest, _manifest(skin_id, name, stored, clips))


def delete_skin(skin_id: str, user_dir: Path) -> bool:
    """Delete a user skin. Builtin skins live elsewhere and can never be reached."""
    if not ID_RE.match(skin_id or ""):
        return False
    base = Path(user_dir).resolve()
    target = base / skin_id
    if target.is_symlink() or not target.is_dir() or target.resolve().parent != base:
        return False
    shutil.rmtree(target)
    return True


def preview(skin: Skin, size: int = 96) -> str:
    """First frame as a small PNG data URL; always fits one control-channel line."""
    try:
        with Image.open(skin.main) as img:
            frame = img.convert("RGBA")
    except Exception as exc:
        raise SkinError(f"unreadable image: {skin.main.name}") from exc
    frame.thumbnail((size, size), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    frame.save(out, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def adjust_colors(img: Image.Image, hue: int = 0, saturation: int = 100) -> Image.Image:
    """Rotate hue (degrees) and scale saturation (percent), keeping alpha."""
    if hue % 360 == 0 and saturation == 100:
        return img
    rgba = img.convert("RGBA")
    h, s, v = rgba.convert("RGB").convert("HSV").split()
    shift = round((hue % 360) * 256 / 360)
    h = h.point(lambda x: (x + shift) % 256)
    s = s.point(lambda x: min(255, x * saturation // 100))
    out = Image.merge("HSV", (h, s, v)).convert("RGB").convert("RGBA")
    out.putalpha(rgba.getchannel("A"))
    return out
