"""Translations for the menu, tray and Appearance section. Missing text falls back to English."""

from __future__ import annotations

from typing import Dict, Tuple

LANGS: Tuple[str, ...] = ("vi", "en", "ja", "ko", "zh", "fr", "es", "de")
LANG_NAMES: Dict[str, str] = {
    "vi": "Tiếng Việt", "en": "English", "ja": "日本語", "ko": "한국어",
    "zh": "中文", "fr": "Français", "es": "Español", "de": "Deutsch",
}


def normalize(lang: str) -> str:
    return lang if lang in LANGS else "en"


def _row(*values: str) -> Dict[str, str]:
    return dict(zip(LANGS, values, strict=True))


# Order: vi, en, ja, ko, zh, fr, es, de
STRINGS: Dict[str, Dict[str, str]] = {
    "settings": _row("Cài đặt...", "Settings...", "設定...", "설정...", "设置...", "Paramètres...", "Ajustes...", "Einstellungen..."),
    "chat": _row("Chat với Jarvis...", "Chat with Jarvis...", "Jarvis とチャット...", "Jarvis와 채팅...", "与 Jarvis 聊天...", "Discuter avec Jarvis...", "Chatear con Jarvis...", "Mit Jarvis chatten..."),
    "talk": _row("Nói với Jarvis", "Talk to Jarvis", "Jarvis に話しかける", "Jarvis에게 말하기", "对 Jarvis 说话", "Parler à Jarvis", "Hablar con Jarvis", "Mit Jarvis sprechen"),
    "chat_click": _row("Bấm vào pet để chat", "Click the pet to chat", "ペットをクリックしてチャット", "펫을 클릭하여 채팅", "点击宠物聊天", "Cliquer sur le pet pour discuter", "Clic en la mascota para chatear", "Zum Chatten auf das Pet klicken"),
    "chat_missing": _row("Chưa tìm thấy app Jarvis. Hãy mở Jarvis một lần trước nhé.", "Jarvis app not found. Please open Jarvis once first.", "Jarvis アプリが見つかりません。一度 Jarvis を起動してください。", "Jarvis 앱을 찾을 수 없습니다. 먼저 Jarvis를 한 번 실행하세요.", "找不到 Jarvis 应用。请先打开一次 Jarvis。", "Application Jarvis introuvable. Ouvrez Jarvis une première fois.", "No se encontró la app Jarvis. Abre Jarvis una vez primero.", "Jarvis-App nicht gefunden. Bitte Jarvis zuerst einmal öffnen."),
    "stats": _row("Thành tựu & Thống kê...", "Achievements & Stats...", "実績と統計...", "업적 및 통계...", "成就与统计...", "Succès et statistiques...", "Logros y estadísticas...", "Erfolge & Statistik..."),
    "roulette": _row("Đoán ly nước (2 ly)", "Glass Roulette (2 glasses)", "グラスルーレット（2杯）", "컵 룰렛 (2잔)", "猜杯游戏（2杯）", "Roulette des verres (2)", "Ruleta de vasos (2)", "Gläser-Roulette (2)"),
    "coin": _row("Tung đồng xu", "Coin Toss", "コイントス", "동전 던지기", "抛硬币", "Pile ou face", "Cara o cruz", "Münzwurf"),
    "bell": _row("Rung chuông gọi pet", "Ring Bell for Pet", "ベルで呼ぶ", "종 울려 부르기", "摇铃呼唤", "Sonner la clochette", "Tocar la campana", "Glocke läuten"),
    "drop": _row("Thả ly nước (Ctrl+Alt+D)", "Drop a Glass (Ctrl+Alt+D)", "グラスを落とす (Ctrl+Alt+D)", "컵 떨어뜨리기 (Ctrl+Alt+D)", "放下杯子 (Ctrl+Alt+D)", "Lâcher un verre (Ctrl+Alt+D)", "Soltar un vaso (Ctrl+Alt+D)", "Glas fallen lassen (Ctrl+Alt+D)"),
    "ambush_now": _row("Rình bắt trỏ chuột ngay!", "Ambush Cursor Now!", "今すぐカーソルを捕まえる", "지금 커서 잡기", "立即抓住光标！", "Attraper le curseur !", "¡Atrapar el cursor ya!", "Cursor jetzt fangen!"),
    "ambush_auto": _row("Tự động rình bắt chuột", "Auto Cursor Ambush", "カーソル捕獲を自動化", "커서 자동 잡기", "自动抓光标", "Capture auto du curseur", "Captura automática del cursor", "Cursor automatisch fangen"),
    "hold_frame": _row("Dừng ở frame cuối", "Hold Last Frame", "最後のフレームで停止", "마지막 프레임 유지", "停在最后一帧", "Garder la dernière image", "Mantener el último fotograma", "Letztes Bild halten"),
    "dance": _row("Nhảy theo nhạc", "Dance to Music", "音楽に合わせて踊る", "음악에 맞춰 춤추기", "随音乐跳舞", "Danser sur la musique", "Bailar con la música", "Zur Musik tanzen"),
    "sound": _row("Âm thanh", "Sound", "サウンド", "소리", "声音", "Son", "Sonido", "Ton"),
    "sound_normal": _row("Bình thường", "Normal (always on)", "通常", "보통", "正常", "Normal", "Normal", "Normal"),
    "sound_pause": _row("Tự dừng khi app khác phát", "Pause while other apps play", "他アプリ再生中は停止", "다른 앱 재생 시 일시정지", "其他应用播放时暂停", "Pause si une autre appli joue", "Pausar si otra app suena", "Pause, wenn andere Apps spielen"),
    "sound_mute": _row("Tắt tiếng", "Mute", "ミュート", "음소거", "静音", "Muet", "Silenciar", "Stumm"),
    "pause": _row("Tạm dừng / Tiếp tục", "Pause / Resume", "一時停止 / 再開", "일시정지 / 재개", "暂停 / 继续", "Pause / Reprendre", "Pausar / Reanudar", "Pause / Weiter"),
    "click_through": _row("Xuyên chuột (Ctrl+Alt+R)", "Click-Through (Ctrl+Alt+R)", "クリック透過 (Ctrl+Alt+R)", "클릭 통과 (Ctrl+Alt+R)", "鼠标穿透 (Ctrl+Alt+R)", "Clic traversant (Ctrl+Alt+R)", "Clic a través (Ctrl+Alt+R)", "Durchklicken (Ctrl+Alt+R)"),
    "hide": _row("Ẩn pet (Ctrl+Alt+H)", "Hide Pet (Ctrl+Alt+H)", "ペットを隠す (Ctrl+Alt+H)", "펫 숨기기 (Ctrl+Alt+H)", "隐藏宠物 (Ctrl+Alt+H)", "Masquer (Ctrl+Alt+H)", "Ocultar (Ctrl+Alt+H)", "Ausblenden (Ctrl+Alt+H)"),
    "snap": _row("Đưa pet về cạnh màn hình", "Snap to Screen Edge", "画面の端に戻す", "화면 가장자리로", "回到屏幕边缘", "Revenir au bord", "Volver al borde", "An den Rand setzen"),
    "bgm": _row("Nhạc nền", "Background Music", "BGM", "배경 음악", "背景音乐", "Musique de fond", "Música de fondo", "Hintergrundmusik"),
    "bgm_next": _row("Bài tiếp theo", "Next Track", "次の曲", "다음 곡", "下一首", "Piste suivante", "Siguiente pista", "Nächster Titel"),
    "language": _row("Ngôn ngữ", "Language", "言語", "언어", "语言", "Langue", "Idioma", "Sprache"),
    "quit": _row("Thoát", "Quit", "終了", "종료", "退出", "Quitter", "Salir", "Beenden"),
    "appearance": _row("Giao diện", "Appearance", "外観", "모양", "外观", "Apparence", "Apariencia", "Aussehen"),
    "skin": _row("Giao diện pet", "Skin", "スキン", "스킨", "皮肤", "Habillage", "Aspecto", "Skin"),
    "preview": _row("Xem trước", "Preview", "プレビュー", "미리보기", "预览", "Aperçu", "Vista previa", "Vorschau"),
    "import_file": _row("Nhập ảnh...", "Import image...", "画像を読み込む...", "이미지 가져오기...", "导入图片...", "Importer une image...", "Importar imagen...", "Bild importieren..."),
    "import_folder": _row("Nhập thư mục...", "Import folder...", "フォルダーを読み込む...", "폴더 가져오기...", "导入文件夹...", "Importer un dossier...", "Importar carpeta...", "Ordner importieren..."),
    "delete_skin": _row("Xóa skin này", "Delete this skin", "このスキンを削除", "이 스킨 삭제", "删除此皮肤", "Supprimer cet habillage", "Eliminar este aspecto", "Diesen Skin löschen"),
    "confirm_delete": _row("Xóa vĩnh viễn skin này?", "Permanently delete this skin?", "このスキンを完全に削除しますか？", "이 스킨을 영구 삭제할까요?", "永久删除此皮肤？", "Supprimer définitivement cet habillage ?", "¿Eliminar este aspecto para siempre?", "Diesen Skin endgültig löschen?"),
    "import_failed": _row("Không nhập được skin", "Could not import skin", "スキンを読み込めません", "스킨을 가져올 수 없습니다", "无法导入皮肤", "Échec de l'importation", "No se pudo importar", "Import fehlgeschlagen"),
    "size": _row("Kích thước", "Size", "サイズ", "크기", "大小", "Taille", "Tamaño", "Größe"),
    "hue": _row("Sắc độ", "Hue", "色相", "색조", "色相", "Teinte", "Tono", "Farbton"),
    "saturation": _row("Độ bão hòa", "Saturation", "彩度", "채도", "饱和度", "Saturation", "Saturación", "Sättigung"),
    "opacity": _row("Độ đục", "Opacity", "不透明度", "불투명도", "不透明度", "Opacité", "Opacidad", "Deckkraft"),
    "name": _row("Tên pet", "Pet name", "ペットの名前", "펫 이름", "宠物名字", "Nom du compagnon", "Nombre de la mascota", "Name des Begleiters"),
    "apply": _row("Áp dụng", "Apply", "適用", "적용", "应用", "Appliquer", "Aplicar", "Übernehmen"),
    "reset": _row("Đặt lại giao diện", "Reset appearance", "外観をリセット", "모양 초기화", "重置外观", "Réinitialiser l'apparence", "Restablecer apariencia", "Aussehen zurücksetzen"),
    "hidden_title": _row("Đã ẩn pet", "Pet hidden", "ペットを隠しました", "펫을 숨겼습니다", "宠物已隐藏", "Compagnon masqué", "Mascota oculta", "Begleiter ausgeblendet"),
    "hidden_body": _row("Bấm Ctrl+Alt+H để hiện lại.", "Press Ctrl+Alt+H to show it again.", "Ctrl+Alt+Hで再表示します。", "Ctrl+Alt+H로 다시 표시합니다.", "按 Ctrl+Alt+H 重新显示。", "Ctrl+Alt+H pour le réafficher.", "Pulsa Ctrl+Alt+H para mostrarla.", "Mit Strg+Alt+H wieder einblenden."),
}


def tr(key: str, lang: str) -> str:
    row = STRINGS[key]
    return row.get(lang) or row["en"]
