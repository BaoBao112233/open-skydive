"""Opens the chat box of the Jarvis desktop app next to the pet.

The app is single-instance: starting it again only hands these arguments to
the running copy, and starts Jarvis when it is not running yet.
"""

from __future__ import annotations

import ctypes
import json
import subprocess
from pathlib import Path
from typing import Tuple

ROOT = Path(__file__).resolve().parent.parent
EXE_NAMES = ("jarvis-desktop.exe", "Jarvis.exe")
ANY_PROCESS = -1


def find_app(data_dir: Path, root: Path = ROOT) -> Path | None:
    """The copy that ran last (app.json, written by the app), else the built one."""
    found = []
    try:
        exe = json.loads((data_dir / "app.json").read_text(encoding="utf-8"))["exe"]
        if isinstance(exe, str):
            found.append(Path(exe))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    release = root / "app" / "desktop" / "src-tauri" / "target" / "release"
    found += [release / name for name in EXE_NAMES]
    names = {name.lower() for name in EXE_NAMES}
    return next((p for p in found if p.name.lower() in names and p.is_absolute() and p.is_file()), None)


def open_chat(data_dir: Path, box: Tuple[int, int, int, int], listen: bool = False) -> bool:
    """`box` is the pet's x, y, width and height in screen pixels."""
    exe = find_app(data_dir)
    if exe is None:
        return False
    args = [str(exe), "--pet-chat", ",".join(str(int(v)) for v in box)]
    if listen:
        args.append("--listen")
    try:
        # The click gave this process the right to change the foreground window; pass it on.
        ctypes.windll.user32.AllowSetForegroundWindow(ANY_PROCESS)
        subprocess.Popen(args, cwd=exe.parent, close_fds=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True
