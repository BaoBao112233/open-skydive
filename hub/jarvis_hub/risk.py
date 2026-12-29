"""Khi nào một bước chạy nền phải hỏi người dùng, ngoài cổng an toàn của brain.

Người dùng thường không nhìn vào cửa sổ đang chạy nền, nên ở đây hỏi rộng hơn brain.
Thừa một từ chỉ làm hỏi thêm một lần; thiếu một từ có thể gửi hoặc xóa nhầm.
"""

from __future__ import annotations

import re
import unicodedata

from openskydive.decide.local import risky as _brain_risky

_WORDS = re.compile(
    r"\b("
    r"send|post|submit|delete|remove|discard|erase|order|buy|purchase|pay|check\s?out|publish|reply|transfer|"
    r"uninstall|unsubscribe|empty|wipe|sign|donate|bid|book now|place|"
    r"gửi|đăng(?!\s+(nhập|ký|kí|xuất))|xóa|xoá|gỡ|bỏ(?!\s+(qua|chọn))|hủy đơn|huỷ đơn|đặt (vé|ngay|hàng|mua|lệnh|cọc)|mua|"
    r"trả lời|trả tiền|nhắn|chuyển (khoản|tiền)|thanh toán|nạp|rút|xuất bản|phát hành|ủng hộ|ký|"
    r"envo(yer|yez|ie|i)|supprime[rz]?|command(er|ez|e)|répond(re|ez|s)|publi(er|ez|e)|achet(er|ez)|acheter|pa(yer|yez|ie)|"
    r"retirer|effacer|valider|"
    r"absenden|senden|bestell(en|ung)|kaufen|löschen|entfernen|überweis(en|ung)|antworten|veröffentlichen|(be)?zahlen|kostenpflichtig|"
    r"env(iar|íe|ía|ia)|responder|quitar|elimin(ar|e|a)|borr(ar|e|a)|compr(ar|e|a)|pag(ar|ue|a)|pedido|publi(car|que|ca)|pedir"
    r")\b",
    re.I,
)
_PLAIN = re.compile(
    "送信|返信|注文|購入|削除|消去|投稿|支払|送金|公開|送って|"
    "发送|提交|下单|订单|购买|删除|移除|回复|付款|支付|转账|发布|清空|"
    "보내|전송|제출|주문|구매|삭제|제거|답장|결제|송금|게시"
)
# Tên nút không cho biết nút làm gì: phải xét cả việc được giao.
_VAGUE = re.compile(
    r"(ok|okay|yes|confirm|continue|next|apply|done|go|submit|proceed|accept|agree|"
    r"có|đồng ý|xác nhận|tiếp tục|tiếp|chấp nhận|xong|"
    r"oui|confirmer|continuer|suivant|accepter|ja|bestätigen|weiter|sí|si|confirmar|continuar|siguiente|aceptar|"
    r"はい|確認|続行|次へ|是|确定|确认|继续|下一步|예|확인|계속|다음)",
    re.I,
)


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).replace("&", "").split())


def risky(text: str) -> bool:
    text = _norm(text)
    return bool(_brain_risky(text) or _WORDS.search(text) or _PLAIN.search(text))


def pressing(name: str, task: str) -> bool:
    """Bấm phần tử tên `name` để làm `task` có cần hỏi không."""
    name = _norm(name)
    if risky(name):
        return True
    return (not re.search(r"\w", name) or bool(_VAGUE.fullmatch(name.strip(" .!…")))) and risky(task)


def says_enter(task: str) -> bool:
    """Chính người dùng bảo nhấn Enter."""
    return bool(re.search(r"\b(enter|return|entrée|intro|eingabe)\b|エンター|回车|엔터", task, re.I))
