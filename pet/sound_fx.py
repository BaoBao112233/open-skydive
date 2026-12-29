"""Zero-dependency Windows audio helpers: synthesized bonk/corner SFX + looped MP3/WAV music via MCI."""

from __future__ import annotations

import ctypes
import math
import os
import struct
import threading
import wave
import winsound

winmm = ctypes.windll.winmm
MUSIC_ALIAS = "jarvis_pet_bgm"
SFX_ALIAS = "jarvis_pet_sfx"
_mci_lock = threading.Lock()


def _mci_cmd(cmd: str) -> int:
    with _mci_lock:
        try:
            buf = ctypes.create_unicode_buffer(256)
            return int(winmm.mciSendStringW(cmd, buf, 255, None))
        except Exception:
            return -1


def _write_wav(path: str, samples: list[float], sample_rate: int = 22050) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(bytes(frames))


def ensure_sfx_files(audio_dir: str) -> tuple[str, str]:
    """Generate soft cute bonk.wav and cheer_corner.wav if missing."""
    os.makedirs(audio_dir, exist_ok=True)
    bonk_path = os.path.join(audio_dir, "bonk.wav")
    corner_path = os.path.join(audio_dir, "corner_hit.wav")
    sr = 22050

    if not os.path.isfile(bonk_path):
        dur = 0.085
        n = int(sr * dur)
        samples = []
        for i in range(n):
            t = i / sr
            # Soft rubbery pitch drop (squeak-bonk)
            freq = 520.0 * math.exp(-t * 14.0) + 140.0
            env = math.sin(math.pi * min(1.0, t / 0.008)) * math.exp(-t * 28.0)
            samples.append(0.32 * env * math.sin(2.0 * math.pi * freq * t))
        _write_wav(bonk_path, samples, sr)

    if not os.path.isfile(corner_path):
        # Cheerful tiny C6-E6-G6-C7 sparkle chime
        notes = [(1046.5, 0.0, 0.14), (1318.5, 0.07, 0.16), (1568.0, 0.14, 0.18), (2093.0, 0.21, 0.28)]
        total_dur = 0.55
        n = int(sr * total_dur)
        samples = [0.0] * n
        for freq, start, ndur in notes:
            s_idx = int(start * sr)
            e_idx = min(n, int((start + ndur) * sr))
            for i in range(s_idx, e_idx):
                t = (i - s_idx) / sr
                env = min(1.0, t / 0.008) * math.exp(-t * 9.0)
                samples[i] += 0.22 * env * math.sin(2.0 * math.pi * freq * t)
        _write_wav(corner_path, samples, sr)

    return bonk_path, corner_path


def play_sfx(path: str, volume: int = 100) -> None:
    """Play a WAV/MP3 sound on the effects MCI channel with 0..100 volume."""
    if not path or not os.path.isfile(path):
        return
    vol = max(0, min(100, int(volume)))
    if vol <= 0:
        return
    alias = SFX_ALIAS
    _mci_cmd(f"stop {alias}")
    _mci_cmd(f"close {alias}")
    rc = _mci_cmd(f'open "{path}" type mpegvideo alias {alias}')
    if rc == 0:
        _mci_cmd(f"setaudio {alias} volume to {vol * 10}")
        _mci_cmd(f"play {alias}")
        return
    try:
        winsound.PlaySound(
            path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        )
    except Exception:
        pass


def set_sfx_volume(volume: int) -> None:
    vol = max(0, min(100, int(volume)))
    _mci_cmd(f"setaudio {SFX_ALIAS} volume to {vol * 10}")


def stop_sfx_channels() -> None:
    _mci_cmd(f"stop {SFX_ALIAS}")
    _mci_cmd(f"close {SFX_ALIAS}")


class SoundBank:
    """Plays audio/sfx/<event>.wav|mp3 if the user provides one, else a synthesized chime."""

    CHIME_EVENTS = ("corner", "cheers", "roulette_win", "achievement", "break")

    def __init__(self, audio_dir: str, fallback_bonk: str, fallback_corner: str) -> None:
        self.audio_dir = audio_dir
        self.fallback_bonk = fallback_bonk
        self.fallback_corner = fallback_corner

    def pick(self, event: str) -> str:
        for ext in (".wav", ".mp3"):
            path = os.path.join(self.audio_dir, "sfx", event + ext)
            if os.path.isfile(path):
                return path
        return self.fallback_corner if event in self.CHIME_EVENTS else self.fallback_bonk

    def play(self, event: str, play_audio: bool = True, volume: int = 80) -> None:
        if play_audio:
            play_sfx(self.pick(event), volume=volume)


def find_default_music(audio_dir: str) -> str | None:
    if not os.path.isdir(audio_dir):
        return None
    for folder in (audio_dir, os.path.join(audio_dir, "bgm")):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            low = name.lower()
            if low in ("bonk.wav", "corner_hit.wav"):
                continue
            if low.endswith((".mp3", ".wav", ".wma")):
                return os.path.join(folder, name)
    return None


class MusicPlayer:
    """Loop background MP3/WAV via Windows built-in WinMM MCI with live volume control."""

    def __init__(self) -> None:
        self.playing_path: str | None = None
        self.volume: int = 70  # 0..100
        self.paused: bool = False

    def set_volume(self, volume: int) -> None:
        self.volume = max(0, min(100, int(volume)))
        if self.playing_path:
            _mci_cmd(f"setaudio {MUSIC_ALIAS} volume to {self.volume * 10}")

    def play_loop(self, path: str, volume: int | None = None) -> bool:
        if not path or not os.path.isfile(path):
            return False
        if volume is not None:
            self.volume = max(0, min(100, int(volume)))
        self.stop()
        rc = _mci_cmd(f'open "{path}" type mpegvideo alias {MUSIC_ALIAS}')
        if rc != 0:
            rc = _mci_cmd(f'open "{path}" alias {MUSIC_ALIAS}')
            if rc != 0:
                return False
        _mci_cmd(f"setaudio {MUSIC_ALIAS} volume to {self.volume * 10}")
        rc_play = _mci_cmd(f"play {MUSIC_ALIAS} repeat")
        if rc_play != 0:
            _mci_cmd(f"play {MUSIC_ALIAS}")
        self.playing_path = path
        self.paused = False
        return True

    def pause(self) -> None:
        if self.playing_path and not self.paused:
            _mci_cmd(f"pause {MUSIC_ALIAS}")
            self.paused = True

    def resume(self) -> None:
        if self.playing_path and self.paused:
            _mci_cmd(f"setaudio {MUSIC_ALIAS} volume to {self.volume * 10}")
            rc = _mci_cmd(f"resume {MUSIC_ALIAS}")
            if rc != 0:
                _mci_cmd(f"play {MUSIC_ALIAS} repeat")
            self.paused = False

    def stop(self) -> None:
        _mci_cmd(f"stop {MUSIC_ALIAS}")
        _mci_cmd(f"close {MUSIC_ALIAS}")
        self.playing_path = None
        self.paused = False
