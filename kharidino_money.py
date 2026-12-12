"""Exact Iranian money normalization for Kharidino.

All persisted marketplace prices are integer TOMAN. Convert RIAL input at
the boundary; never mix the two units in database arithmetic.
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Literal

Currency = Literal["toman", "rial"]


class MoneyInputError(ValueError):
    """Raised when an amount is ambiguous, invalid, or outside supported bounds."""


_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_CURRENCY_TOKENS = {
    "تومانى": "toman",
    "تومان": "toman",
    "تومن": "toman",
    "ریال": "rial",
    "ريال": "rial",
}
_MULTIPLIERS = {
    "هزار": Decimal("1000"),
    "میلیون": Decimal("1000000"),
    "ميليون": Decimal("1000000"),
    "ملیون": Decimal("1000000"),
    "میلیارد": Decimal("1000000000"),
    "ميليارد": Decimal("1000000000"),
}


def _unit(value: str | None) -> Currency | None:
    if value is None or not str(value).strip():
        return None
    token = str(value).strip().lower()
    aliases = {
        "toman": "toman", "tomans": "toman", "tmn": "toman",
        "rial": "rial", "rials": "rial", "irr": "rial",
        **_CURRENCY_TOKENS,
    }
    normalized = aliases.get(token)
    if normalized is None:
        raise MoneyInputError("واحد پول باید تومان یا ریال باشد.")
    return normalized  # type: ignore[return-value]


def parse_money_to_toman(
    value: str | int | float | Decimal,
    currency: str | None = None,
    *,
    default_currency: Currency = "toman",
    allow_zero: bool = True,
) -> int:
    """Parse a user-entered amount and return an integer number of tomans.

    Persian/Arabic digits, grouping separators, Persian unit words, and
    explicit rial/toman labels are supported. A supplied currency wins over
    a textual label; otherwise the label is used, then the safe default.
    Rials are divided by ten and rounded to the nearest toman (half-up).
    """
    if isinstance(value, bool) or value is None:
        raise MoneyInputError("مبلغ معتبر نیست.")
    raw = str(value).translate(_DIGITS).strip()
    if not raw:
        raise MoneyInputError("مبلغ را وارد کنید.")

    detected_currency = None
    for token, unit in _CURRENCY_TOKENS.items():
        if token in raw:
            detected_currency = unit
            raw = raw.replace(token, " ")
            break

    multiplier = Decimal("1")
    for token, factor in _MULTIPLIERS.items():
        if token in raw:
            multiplier = factor
            raw = raw.replace(token, " ")
            break

    raw = raw.replace("٬", "").replace(",", "").replace(" ", "").replace("_", "")
    raw = raw.replace("٫", ".")
    if not re.fullmatch(r"\+?\d+(?:\.\d+)?", raw):
        raise MoneyInputError("مبلغ باید فقط شامل عدد و جداکننده معتبر باشد.")

    try:
        amount = Decimal(raw) * multiplier
    except InvalidOperation as exc:
        raise MoneyInputError("مبلغ معتبر نیست.") from exc

    if not amount.is_finite() or amount < 0:
        raise MoneyInputError("مبلغ نمی‌تواند منفی یا نامعتبر باشد.")
    if amount == 0 and not allow_zero:
        raise MoneyInputError("مبلغ باید بیشتر از صفر باشد.")

    selected_currency = _unit(currency) or detected_currency or _unit(default_currency)
    if selected_currency is None:
        raise MoneyInputError("واحد پول مشخص نیست.")

    toman = amount if selected_currency == "toman" else amount / Decimal("10")
    if toman > Decimal("9000000000000000"):
        raise MoneyInputError("مبلغ از سقف مجاز سامانه بیشتر است.")
    result = int(toman.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return result


def rial_from_toman(amount_toman: int) -> int:
    """Convert stored integer tomans to exact rials."""
    if isinstance(amount_toman, bool) or not isinstance(amount_toman, int) or amount_toman < 0:
        raise MoneyInputError("مبلغ ذخیره‌شده باید عدد صحیح نامنفی به تومان باشد.")
    return amount_toman * 10


def format_toman(amount_toman: int, *, persian_digits: bool = True, unit: bool = True) -> str:
    """Format a stored toman amount for Persian UI and invoices."""
    if isinstance(amount_toman, bool) or not isinstance(amount_toman, int) or amount_toman < 0:
        raise MoneyInputError("مبلغ ذخیره‌شده باید عدد صحیح نامنفی به تومان باشد.")
    result = f"{amount_toman:,}"
    if persian_digits:
        result = result.translate(_PERSIAN_DIGITS)
    return result + (" تومان" if unit else "")
