import pytest

from app.utils import convert_to_shortcode, decode_shortcode


@pytest.mark.parametrize("n", [1, 61, 62, 63, 3843, 3844, 10**9, 2**53])
def test_base62_round_trip(n):
    assert decode_shortcode(convert_to_shortcode(n)) == n


def test_base62_uses_only_url_safe_characters():
    code = convert_to_shortcode(2**40)
    assert code.isalnum()


def test_base62_is_order_preserving_in_length():
    assert len(convert_to_shortcode(61)) == 1
    assert len(convert_to_shortcode(62)) == 2
    assert len(convert_to_shortcode(62**2)) == 3
