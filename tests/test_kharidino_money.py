import pytest

from kharidino_money import (
    MoneyInputError,
    format_toman,
    parse_money_to_toman,
    rial_from_toman,
)


@pytest.mark.parametrize(
    ("raw", "currency", "expected"),
    [
        ("۱۰۰۰۰۰۰ ریال", None, 100000),
        ("۱٬۲۵۰٬۰۰۰ ریال", None, 125000),
        ("۲۵۰,۰۰۰ تومان", None, 250000),
        ("250000", "rial", 25000),
        ("۲.۵ میلیون تومان", None, 2500000),
        ("۱ میلیارد تومان", None, 1000000000),
        ("۱۰۰۰۰۰۰ ریال", "toman", 1000000),
        ("۱۲۳۴", None, 1234),
        ("١٢٣٤٥ تومان", None, 12345),
    ],
)
def test_parse_money_to_toman(raw, currency, expected):
    assert parse_money_to_toman(raw, currency) == expected


def test_rial_rounds_half_up_to_nearest_toman():
    assert parse_money_to_toman("۱۵ ریال") == 2
    assert parse_money_to_toman("۱۴ ریال") == 1


def test_zero_and_positive_policy():
    assert parse_money_to_toman("۰") == 0
    with pytest.raises(MoneyInputError):
        parse_money_to_toman("۰", allow_zero=False)


@pytest.mark.parametrize("raw", ["", "-100", "12abc", "۱٫۲٫۳", "NaN", "Infinity"])
def test_invalid_amounts_are_rejected(raw):
    with pytest.raises(MoneyInputError):
        parse_money_to_toman(raw)


def test_conversion_and_persian_formatting():
    assert rial_from_toman(125000) == 1250000
    assert format_toman(125000) == "۱۲۵,۰۰۰ تومان"
    assert format_toman(125000, persian_digits=False, unit=False) == "125,000"


def test_invalid_stored_values_are_rejected():
    with pytest.raises(MoneyInputError):
        rial_from_toman(-1)
    with pytest.raises(MoneyInputError):
        format_toman(True)
