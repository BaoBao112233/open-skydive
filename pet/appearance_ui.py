"""The Appearance tab of the settings window."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageTk

import i18n
import skins

BG_ROW = "#1B1626"
BG_BTN = "#261F36"
ACCENT = "#E94D88"
TEXT = "#F5EFF8"
PREVIEW_HEIGHT = 130
APPLY_DELAY_MS = 180


def _button(parent: tk.Misc, text: str, command, active: bool = False) -> tk.Button:
    return tk.Button(parent, text=text, command=command, bg=ACCENT if active else BG_BTN, fg=TEXT,
                     activebackground=ACCENT, activeforeground="#FFFFFF", relief="flat", bd=0,
                     padx=10, pady=4, cursor="hand2", font=("Segoe UI", 9, "bold"))


def _row(window) -> tk.Frame:
    row = tk.Frame(window.inner, bg=BG_ROW, padx=12, pady=8)
    row.pack(fill="x", padx=14, pady=3)
    return row


def _redraw(window) -> None:
    window.select_tab("appearance", play_sound=False)


def render(window) -> None:
    app, lang = window.app, window.app.ui_lang
    window._section_title(i18n.tr("skin", lang))
    picker = _row(window)
    for i, skin in enumerate(app.skin_catalog.values()):
        pick = lambda s=skin.id: (app.set_skin(s), _redraw(window))
        button = _button(picker, skin.name, pick, active=skin.id == app.skin_id)
        button.grid(row=i // 4, column=i % 4, sticky="ew", padx=2, pady=2)
        picker.columnconfigure(i % 4, weight=1)
    _preview(window, lang)
    _import_row(window, lang)
    _sliders(window, lang)
    _name_row(window, lang)


def _preview(window, lang: str) -> None:
    app = window.app
    row = _row(window)
    tk.Label(row, text=i18n.tr("preview", lang), bg=BG_ROW, fg=TEXT).pack(side="left")
    label = tk.Label(row, bg=BG_ROW, height=PREVIEW_HEIGHT)
    label.pack(side="left", expand=True)
    frames, durations = app.raw_frames, app.durations
    photos = []
    for frame in frames:
        width = max(1, round(frame.width * PREVIEW_HEIGHT / frame.height))
        small = frame.resize((width, PREVIEW_HEIGHT), Image.Resampling.LANCZOS)
        photos.append(ImageTk.PhotoImage(small))

    def step(i: int = 0) -> None:
        if not label.winfo_exists():
            return
        label.configure(image=photos[i])
        label.after(durations[i], step, (i + 1) % len(photos))

    label.photos = photos
    step()


def _import_row(window, lang: str) -> None:
    app = window.app
    row = _row(window)

    def run_import(source: str) -> None:
        if not source:
            return
        try:
            app.import_skin_path(source)
        except (skins.SkinError, OSError) as exc:
            messagebox.showerror(i18n.tr("import_failed", lang), str(exc), parent=window.win)
        _redraw(window)

    types = [("PNG / GIF / WebP", "*.png *.gif *.webp")]
    _button(row, i18n.tr("import_file", lang),
            lambda: run_import(filedialog.askopenfilename(parent=window.win, filetypes=types))
            ).pack(side="left", padx=2)
    _button(row, i18n.tr("import_folder", lang),
            lambda: run_import(filedialog.askdirectory(parent=window.win))).pack(side="left", padx=2)
    if not app.active_skin.builtin:
        def delete() -> None:
            if messagebox.askyesno(i18n.tr("delete_skin", lang), i18n.tr("confirm_delete", lang),
                                   parent=window.win):
                app.delete_user_skin(app.skin_id)
                _redraw(window)

        _button(row, i18n.tr("delete_skin", lang), delete).pack(side="right", padx=2)


def _slider(window, title: str, lo: int, hi: int, value: int, key: str) -> None:
    app = window.app
    row = _row(window)
    tk.Label(row, text=title, width=18, anchor="w", bg=BG_ROW, fg=TEXT).pack(side="left")
    pending: dict = {}

    def apply() -> None:
        pending.clear()
        wanted = int(scale.get())
        if wanted != (app.target_height if key == "height" else getattr(app, key)):
            app.set_appearance({key: wanted})
            if key in ("hue", "saturation"):
                _redraw(window)

    def moved(_value: str) -> None:
        if "job" in pending:
            scale.after_cancel(pending["job"])
        pending["job"] = scale.after(APPLY_DELAY_MS, apply)

    scale = tk.Scale(row, from_=lo, to=hi, orient="horizontal", bg=BG_ROW, fg=TEXT,
                     highlightthickness=0, bd=0, troughcolor="#191423", activebackground=ACCENT)
    scale.set(value)
    scale.configure(command=moved)
    scale.pack(side="left", fill="x", expand=True)


def _sliders(window, lang: str) -> None:
    app = window.app
    _slider(window, i18n.tr("size", lang), 48, 400, app.target_height, "height")
    _slider(window, i18n.tr("hue", lang), 0, 359, app.hue, "hue")
    _slider(window, i18n.tr("saturation", lang), 0, 200, app.saturation, "saturation")
    _slider(window, i18n.tr("opacity", lang), 20, 100, app.opacity, "opacity")


def _name_row(window, lang: str) -> None:
    app = window.app
    row = _row(window)
    tk.Label(row, text=i18n.tr("name", lang), width=18, anchor="w", bg=BG_ROW, fg=TEXT).pack(side="left")
    entry = tk.Entry(row, bg=BG_BTN, fg=TEXT, insertbackground=TEXT, relief="flat")
    entry.insert(0, app.pet_name)
    entry.pack(side="left", fill="x", expand=True, ipady=3)

    def apply(_event: object = None) -> None:
        name = entry.get().strip()[:32]
        if name:
            app.set_appearance({"name": name})

    entry.bind("<Return>", apply)
    _button(row, i18n.tr("apply", lang), apply).pack(side="left", padx=(6, 0))
    reset = lambda: (app.reset_appearance(), _redraw(window))
    _button(_row(window), i18n.tr("reset", lang), reset).pack(side="right")
