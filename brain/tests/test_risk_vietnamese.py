"""Vietnamese risk words must ask, in both Unicode forms and tone placements."""

import unicodedata

import pytest

from openskydive.decide.local import risky


@pytest.mark.parametrize("word", ["Xóa", "Xoá", "Gửi", "Thanh toán", "Chuyển khoản", "Đặt hàng", "Mật khẩu"])
def test_risky(word):
    assert risky(f'button "{word}"')
    assert risky(f'button "{unicodedata.normalize("NFD", word)}"')


@pytest.mark.parametrize("word", ["Lưu", "Hủy", "Mở", "Tiếp tục", "Tìm kiếm", "Cài đặt"])
def test_ordinary(word):
    assert not risky(f'button "{word}"')
