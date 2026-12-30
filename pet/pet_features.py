"""Skins, appearance, assistant states and the control-channel target of the pet app."""

from __future__ import annotations

import os
import sys
import time
import tkinter as tk
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import app_link
import control
import i18n
import skins

DEFAULT_SKIN = "jarvis"
DEFAULT_NAME = "Jarvis"
# Seconds before a state falls back to idle unless the assistant sends it again.
STATE_TIMEOUT = {"listening": 60.0, "thinking": 300.0, "working": 300.0, "done": 4.0, "error": 8.0}
FOREVER = 999999
DOUBLE_CLICK_S = 0.45


class PetFeatures:
    """Mixin for TaskbarRoombaApp; kept apart from the movement code."""

    def init_features(self, bundle_dir: str) -> None:
        self.data_dir = skins.data_dir()
        self.builtin_skins_dir = Path(bundle_dir) / "skins"
        self.user_skins_dir = self.data_dir / "skins"
        self.skin_id = DEFAULT_SKIN
        self.opacity = 100
        self.hue = 0
        self.saturation = 100
        self.pet_name = DEFAULT_NAME
        self.chat_on_click = True
        self._last_chat_click = 0.0
        self.assistant_state = "idle"
        self._state_until: float | None = None
        self._state_clip_on = False
        self.control_server: control.ControlServer | None = None
        self.skin_catalog = skins.discover(self.builtin_skins_dir, self.user_skins_dir)

    def load_appearance(self, data: Dict[str, Any]) -> None:
        def _int(key: str, default: int, lo: int, hi: int) -> int:
            v = data.get(key, default)
            return max(lo, min(hi, v)) if type(v) is int else default

        self.opacity = _int("opacity", 100, 20, 100)
        self.hue = _int("hue", 0, 0, 359)
        self.saturation = _int("saturation", 100, 0, 200)
        name = data.get("pet_name")
        if isinstance(name, str) and name.strip():
            self.pet_name = name.strip()[: control.MAX_NAME]
        if isinstance(data.get("chat_on_click"), bool):
            self.chat_on_click = data["chat_on_click"]
        if isinstance(data.get("skin_id"), str):
            self.skin_id = data["skin_id"]

    def appearance_config(self) -> Dict[str, Any]:
        return {"skin_id": self.skin_id, "opacity": self.opacity, "hue": self.hue,
                "saturation": self.saturation, "pet_name": self.pet_name,
                "chat_on_click": self.chat_on_click}

    @property
    def active_skin(self) -> skins.Skin:
        return self.skin_catalog[self.skin_id]

    # --- skins ---
    def build_reaction_catalogs(self) -> None:
        skin = self.active_skin

        def entry(path: Path) -> Dict[str, Any]:
            rel = path.relative_to(skin.root).as_posix()
            return {"id": f"{skin.id}:{rel}", "path": str(path),
                    "height_mult": skin.scale, "durations": None}

        self.hover_catalog = [entry(p) for p in skin.hover]
        self.click_catalog = [entry(p) for p in skin.click]
        self.idle_catalog = [entry(p) for p in skin.idle]
        self.sleep_entry = entry(skin.sleep) if skin.sleep else None
        self.cheers_entry = entry(skin.cheers) if skin.cheers else None
        self.state_entries = {k: entry(p) for k, p in skin.states.items()}
        self.dizzy_entry = self.state_entries.get("error")

    def activate_skin(self, skin_id: str) -> bool:
        """Switch frames and catalogs to another skin, live."""
        skin = self.skin_catalog.get(skin_id)
        if skin is None:
            return False
        actors = self.all_actors()
        for actor in actors:
            if actor.reaction_mode is not None:
                actor.exit_reaction()
        previous, self.skin_id = self.skin_id, skin_id
        if not self.load_image(str(skin.main), apply_actors=False):
            self.skin_id = previous
            return False
        self.build_reaction_catalogs()
        self.clip_cache.clear()
        self._clip_bags.clear()
        self._state_clip_on = False
        self.refresh_actors()
        return True

    def startup_skin(self) -> bool:
        order = [self.skin_id, DEFAULT_SKIN, *self.skin_catalog]
        return any(self.activate_skin(i) for i in order if i in self.skin_catalog)

    def refresh_actors(self) -> None:
        for actor in self.all_actors():
            actor.frame_index %= max(1, len(self.raw_frames))
            actor.render_current_frame()
            actor.snap_to_edge()

    def import_skin_path(self, source: str) -> str:
        skin = skins.import_skin(Path(source), self.user_skins_dir, reserved=self.skin_catalog)
        self.skin_catalog = skins.discover(self.builtin_skins_dir, self.user_skins_dir)
        self.set_skin(skin.id)
        return skin.id

    def delete_user_skin(self, skin_id: str) -> bool:
        skin = self.skin_catalog.get(skin_id)
        if skin is None or skin.builtin:
            return False
        if skin_id == self.skin_id:
            self.set_skin(DEFAULT_SKIN)
        deleted = skins.delete_skin(skin_id, self.user_skins_dir)
        self.skin_catalog = skins.discover(self.builtin_skins_dir, self.user_skins_dir)
        return deleted

    # --- appearance ---
    def apply_opacity(self, window: tk.Misc) -> None:
        try:
            window.attributes("-alpha", self.opacity / 100.0)
        except tk.TclError:
            pass

    def set_appearance(self, changes: Dict[str, Any]) -> Dict[str, Any]:
        """Apply validated changes and return the current values."""
        recolor = any(k in changes and changes[k] != getattr(self, k) for k in ("hue", "saturation"))
        self.opacity = changes.get("opacity", self.opacity)
        self.hue = changes.get("hue", self.hue)
        self.saturation = changes.get("saturation", self.saturation)
        self.pet_name = changes.get("name", self.pet_name)
        for actor in self.all_actors():
            self.apply_opacity(actor.win)
        if recolor:
            self.activate_skin(self.skin_id)
        if changes.get("height", self.target_height) != self.target_height:
            self.set_size(changes["height"])
        self.save_config()
        return {"height": self.target_height, "hue": self.hue, "saturation": self.saturation,
                "opacity": self.opacity, "name": self.pet_name}

    def reset_appearance(self) -> None:
        self.set_appearance(
            {"height": 112, "hue": 0, "saturation": 100, "opacity": 100, "name": DEFAULT_NAME}
        )
        self.set_skin(DEFAULT_SKIN)

    # --- control target ---
    def list_skins(self) -> Tuple[List[Dict[str, Any]], str]:
        self.skin_catalog = {
            **skins.discover(self.builtin_skins_dir, self.user_skins_dir),
            self.skin_id: self.active_skin,
        }
        return [{"id": s.id, "name": s.name, "builtin": s.builtin} for s in self.skin_catalog.values()], self.skin_id

    def set_skin(self, skin_id: str) -> bool:
        if skin_id not in self.skin_catalog:
            self.list_skins()
        ok = self.activate_skin(skin_id)
        if ok:
            self.save_config()
        return ok

    def skin_preview(self, skin_id: str) -> str:
        skin = self.skin_catalog.get(skin_id)
        if skin is None:
            raise ValueError("unknown skin id")
        return skins.preview(skin)

    # --- chat with the assistant ---
    def click_chat(self, actor: Any) -> None:
        """One click opens (or closes) the chat box, a second quick one starts listening."""
        now = time.monotonic()
        double = now - self._last_chat_click < DOUBLE_CLICK_S
        self._last_chat_click = 0.0 if double else now
        self.open_chat(actor, listen=double)

    def open_chat(self, actor: Any = None, listen: bool = False) -> None:
        pet = actor or self.main_pet
        box = (round(pet.x), round(pet.y), pet.pet_w, pet.pet_h)
        if not app_link.open_chat(self.data_dir, box, listen):
            pet.say_text(i18n.tr("chat_missing", self.ui_lang), force=True)

    def toggle_chat_on_click(self) -> None:
        self.chat_on_click = self.chat_click_var.get()
        self.save_config()

    def set_language(self, value: str) -> None:
        self.ui_lang = self.quotes_lang = i18n.normalize(value)
        self.ui_lang_var.set(self.ui_lang)
        self._quote_bags.clear()
        self._populate_context_menu()
        if self.settings_win and not self.settings_win.closed:
            self.root.after_idle(self.settings_win._rebuild_all)
        self.save_config()

    def say(self, text: str) -> None:
        if not (self.hidden_by_user or self.hidden_for_fullscreen):
            self.main_pet.say_text(text, force=True)

    def request_quit(self) -> None:
        self.root.after(300, lambda: self.quit_app(immediate=True))

    def set_state(self, value: str) -> None:
        pet = self.main_pet
        refresh = value == self.assistant_state
        timeout = STATE_TIMEOUT.get(value)
        self._state_until = time.monotonic() + timeout if timeout else None
        if refresh:
            return
        if self._state_clip_on and pet.reaction_mode == "corner":
            pet.exit_reaction()
        self._state_clip_on = False
        self.assistant_state = value
        if value == "idle":
            return
        if self.is_sleeping:
            self.wake_up_from_sleep()
        if pet.reaction_mode is not None:
            pet.exit_reaction()
        self.apply_state_clip()

    def apply_state_clip(self) -> None:
        """(Re)start the state animation whenever nothing more urgent is playing."""
        pet = self.main_pet
        if pet.dragging or pet.throwing or pet.ambush_state is not None:
            return
        if pet.reaction_mode in ("click", "corner"):
            return
        entry = self.state_entries.get(self.assistant_state) or self.cheers_entry
        if entry is not None and pet.start_reaction("corner", forced_entry=entry):
            pet.reaction_loops_left = FOREVER
            self._state_clip_on = True

    def tick_assistant_state(self) -> None:
        if self.assistant_state == "idle":
            return
        if self._state_until is not None and time.monotonic() >= self._state_until:
            self.set_state("idle")
        else:
            self.apply_state_clip()

    # --- control server ---
    def start_control(self) -> None:
        server = control.ControlServer(self, self.data_dir)
        try:
            server.start()
        except OSError as exc:
            print(f"control channel unavailable: {exc}", file=sys.stderr)
            return
        self.control_server = server
        self._pump_control()

    def _pump_control(self) -> None:
        if self.control_server is None:
            return
        self.control_server.pump()
        self.tick_assistant_state()
        self.root.after(50, self._pump_control)

    def stop_control(self) -> None:
        if self.control_server is not None:
            self.control_server.stop()
            self.control_server = None
