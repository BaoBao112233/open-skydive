"""Lệnh tức thì đa ngôn ngữ: khớp mẫu câu, không gọi model, không tốn token.

Chỉ nhận câu rõ nghĩa hoàn toàn. Câu nhiều bước chỉ khớp khi mọi bước đều
khớp; còn lại trả None để chuyển cho model.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    verb: str  # open | click | fill | type | press | scroll
    target: str = ""  # tên app, tên phần tử hoặc tổ hợp phím
    text: str = ""
    amount: int = 0


LANGUAGES = ("vi", "en", "ja", "ko", "zh", "fr", "es", "de")
_Q = r"[\"'“”‘’«»「」『』]"
_NAME = rf"{_Q}?(?P<t>[^\"“”«»「」『』]+?){_Q}?"
_VALUE = rf"{_Q}?(?P<v>.+?){_Q}?"

# (động từ, mẫu). Thứ tự trong mỗi ngôn ngữ là thứ tự ưu tiên.
_RAW: dict[str, list[tuple[str, str]]] = {
    "vi": [
        ("fill", rf"(?:điền|nhập|gõ)\s+{_VALUE}\s+vào\s+(?:ô|trường|mục)\s+{_NAME}"),
        ("fill", rf"(?:điền|nhập)\s+(?:ô|trường|mục)\s+{_NAME}\s+(?:là|bằng|thành)\s+{_VALUE}"),
        ("click", rf"(?:bấm|nhấn|click|nhấp|ấn)\s+(?:vào\s+)?(?:nút|mục|ô|liên kết|tab)\s+{_NAME}"),
        ("press", r"(?:bấm|nhấn|ấn)\s+(?:phím|tổ hợp phím|tổ hợp)\s+(?P<t>.+)"),
        ("type", rf"gõ\s+{_Q}(?P<v>.+){_Q}"),
        ("down", r"(?:cuộn|lướt|kéo)\s+xuống(?:\s+(?P<n>\d{1,2})\s*(?:nấc|lần|dòng)?)?"),
        ("up", r"(?:cuộn|lướt|kéo)\s+lên(?:\s+(?P<n>\d{1,2})\s*(?:nấc|lần|dòng)?)?"),
        ("open", rf"(?:mở|khởi động|bật)\s+(?:ứng dụng|phần mềm|app)\s+{_NAME}"),
        ("open", r"(?:mở|khởi động)\s+(?P<t>[\w .+-]{2,40})"),
    ],
    "en": [
        ("fill", rf"(?:enter|type|put|fill)\s+{_VALUE}\s+(?:in|into|in the|into the)\s+(?:the\s+)?(?:field|box)\s+{_NAME}"),
        ("fill", rf"(?:fill|set)\s+(?:the\s+)?(?:field|box)\s+{_NAME}\s+(?:to|with|as)\s+{_VALUE}"),
        ("click", rf"(?:click|press|push|tap)\s+(?:on\s+)?(?:the\s+)?(?:button|link|tab|item|checkbox)\s+{_NAME}"),
        ("click", rf"(?:click|tap)\s+(?:on\s+)?{_Q}(?P<t>.+?){_Q}"),
        ("press", r"press\s+(?:the\s+)?(?:keys?\s+)?(?P<t>[\w+ -]+?)(?:\s+keys?)?"),
        ("type", rf"type\s+{_Q}(?P<v>.+){_Q}"),
        ("down", r"scroll\s+down(?:\s+(?P<n>\d{1,2})(?:\s+(?:times|notches|lines))?)?"),
        ("up", r"scroll\s+up(?:\s+(?P<n>\d{1,2})(?:\s+(?:times|notches|lines))?)?"),
        ("open", r"(?:open|launch|start)\s+(?:the\s+)?(?:app\s+)?(?P<t>[\w .+-]{2,40})"),
    ],
    "ja": [
        ("fill", r"「(?P<t>[^」]+)」(?:欄|フィールド)?に「(?P<v>[^」]+)」(?:と|を)入力(?:して(?:ください)?)?"),
        ("click", r"「(?P<t>[^」]+)」(?:ボタン|リンク|タブ)?を(?:クリック|押)(?:して(?:ください)?|する)?"),
        ("type", r"「(?P<v>[^」]+)」と入力(?:して(?:ください)?)?"),
        ("down", r"下に(?:(?P<n>\d{1,2})回)?スクロール(?:して(?:ください)?)?"),
        ("up", r"上に(?:(?P<n>\d{1,2})回)?スクロール(?:して(?:ください)?)?"),
        ("open", r"(?P<t>[\w .+-]{2,40}?)を(?:開いて(?:ください)?|開く|起動して(?:ください)?)"),
    ],
    "ko": [
        (
            "fill",
            rf"{_Q}(?P<t>[^\"'“”‘’]+){_Q}\s*(?:칸|필드|란)?에\s*{_Q}(?P<v>[^\"'“”‘’]+){_Q}\s*입력(?:해\s*줘|해주세요|해)?",
        ),
        (
            "click",
            rf"{_Q}(?P<t>[^\"'“”‘’]+){_Q}\s*(?:버튼|링크|탭)?(?:을|를)?\s*(?:클릭|눌러)(?:해\s*줘|해주세요|해|\s*줘|\s*주세요)?",
        ),
        ("down", r"아래로\s*(?:(?P<n>\d{1,2})번\s*)?스크롤(?:해\s*줘|해주세요|해)?"),
        ("up", r"위로\s*(?:(?P<n>\d{1,2})번\s*)?스크롤(?:해\s*줘|해주세요|해)?"),
        ("open", r"(?P<t>[\w .+-]{1,40}?)(?:을|를)?\s*(?:열어|실행해)(?:\s*줘|\s*주세요)?"),
    ],
    "zh": [
        ("fill", rf"在{_Q}(?P<t>[^\"“”「」]+){_Q}(?:框|栏|字段)?(?:中|里)?(?:输入|填写|填入){_Q}(?P<v>[^\"“”「」]+){_Q}"),
        ("click", rf"(?:点击|单击|按下?){_Q}(?P<t>[^\"“”「」]+){_Q}(?:按钮|链接)?"),
        ("down", r"(?:向下|往下)(?:滚动|滑动)(?:(?P<n>\d{1,2})(?:次|格))?"),
        ("up", r"(?:向上|往上)(?:滚动|滑动)(?:(?P<n>\d{1,2})(?:次|格))?"),
        ("open", r"(?:打开|启动|运行)(?P<t>[\w .+-]{2,40})"),
    ],
    "fr": [
        ("fill", rf"(?:remplis|remplir|saisis|saisir)\s+(?:le\s+champ\s+){_NAME}\s+(?:avec|par)\s+{_VALUE}"),
        ("click", rf"(?:clique|cliquer|cliquez|appuie|appuyez)\s+sur\s+(?:le\s+bouton|le\s+lien|l'onglet)\s+{_NAME}"),
        ("press", r"(?:appuie|appuyez)\s+sur\s+(?:la\s+touche|les\s+touches)\s+(?P<t>.+)"),
        ("down", r"(?:défile|défiler|descends)\s+vers\s+le\s+bas(?:\s+(?P<n>\d{1,2})\s+fois)?"),
        ("up", r"(?:défile|défiler|remonte)\s+vers\s+le\s+haut(?:\s+(?P<n>\d{1,2})\s+fois)?"),
        ("open", r"(?:ouvre|ouvrir|ouvrez|lance|lancer)\s+(?:l'application\s+)?(?P<t>[\w .+-]{2,40})"),
    ],
    "es": [
        ("fill", rf"(?:rellena|escribe|introduce)\s+(?:el\s+campo\s+){_NAME}\s+(?:con|como)\s+{_VALUE}"),
        ("click", rf"(?:haz\s+clic|pulsa|presiona|clic)\s+(?:en\s+)?(?:el\s+botón|el\s+enlace|la\s+pestaña)\s+{_NAME}"),
        ("press", r"(?:pulsa|presiona)\s+(?:la\s+tecla|las\s+teclas)\s+(?P<t>.+)"),
        ("down", r"(?:desplázate|desplaza|baja)\s+hacia\s+abajo(?:\s+(?P<n>\d{1,2})\s+veces)?"),
        ("up", r"(?:desplázate|desplaza|sube)\s+hacia\s+arriba(?:\s+(?P<n>\d{1,2})\s+veces)?"),
        ("open", r"(?:abre|abrir|inicia)\s+(?:la\s+aplicación\s+)?(?P<t>[\w .+-]{2,40})"),
    ],
    "de": [
        ("fill", rf"(?:fülle|setze)\s+(?:das\s+feld\s+){_NAME}\s+(?:mit|auf)\s+{_VALUE}(?:\s+aus)?"),
        ("click", rf"(?:klicke?|drücke?)\s+(?:auf\s+)?(?:den\s+button|die\s+schaltfläche|den\s+link|den\s+knopf)\s+{_NAME}"),
        ("press", r"drücke?\s+(?:die\s+taste|die\s+tasten)\s+(?P<t>.+)"),
        ("down", r"scrolle?\s+nach\s+unten(?:\s+(?P<n>\d{1,2})\s*mal)?"),
        ("up", r"scrolle?\s+nach\s+oben(?:\s+(?P<n>\d{1,2})\s*mal)?"),
        ("open", r"(?:öffne|starte)\s+(?:die\s+app\s+)?(?P<t>[\w .+-]{2,40})"),
    ],
}
_RULES = [(verb, re.compile(p, re.I)) for lang in LANGUAGES for verb, p in _RAW[lang]]
# "và", "and", "," không tách bước: chúng hay nằm trong chính nội dung cần gõ.
_SPLIT = re.compile(r"\s*(?:;|\s(?:rồi|sau đó|then|puis|luego|danach)\s|(?:然后|그리고 나서|それから))\s*", re.I)
_POLITE = re.compile(
    r"^(?:(?:hãy|giúp tôi|làm ơn|jarvis(?: ơi)?|please|bitte|por favor|s'il te plaît|请)[,\s]*)+|"
    r"(?:\s+(?:giúp tôi|đi|nhé|với|please|bitte|por favor))+$",
    re.I,
)
# Tên app chứa các từ này thường là cả một câu nhiệm vụ, không phải tên.
_TASKY = re.compile(r"\b(và|để|trong|cho|của|and|to|in|for|with|et|pour|dans|y|para|en|und|für|mit)\b", re.I)
MAX_STEPS = 12


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _one(text: str) -> Step | None:
    text = _POLITE.sub("", text.strip()).strip(" .!。！")
    for verb, rule in _RULES:
        m = rule.fullmatch(text)
        if not m:
            continue
        got = m.groupdict()
        target, value = (got.get("t") or "").strip(), (got.get("v") or "").strip()
        if verb == "open":
            if _TASKY.search(target) or len(target.split()) > 4:
                continue
            return Step("open", target)
        if verb in ("down", "up"):
            n = int(got.get("n") or 3)
            return Step("scroll", amount=n if verb == "down" else -n) if n else None
        if verb == "press":
            keys = "+".join(re.split(r"[\s+]+", target.lower()))
            return Step("press", keys)
        return Step(verb, target, value)
    return None


def match(text: str) -> list[Step] | None:
    """Các bước của câu lệnh, hoặc None khi cần model."""
    text = normalize(text)
    if not text or len(text) > 1000:
        return None
    steps = [_one(part) for part in _SPLIT.split(text) if part.strip()]
    if not steps or len(steps) > MAX_STEPS or None in steps:
        return None
    return steps  # type: ignore[return-value]
