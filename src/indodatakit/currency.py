"""Exact Indonesian numeric notation. Strings use a comma for decimals."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import re

Number = str | int | float | Decimal
_NUMBER = r"(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,[0-9]+)?"
_AMOUNT = re.compile(
    rf"(?P<pre>[+-]?)\s*(?:(?:rp\.?|idr)\s*)?(?P<post>[+-]?)\s*"
    rf"(?P<amount>{_NUMBER})\s*"
    r"(?P<scale>rb|ribu|jt|juta|miliar|milyar|triliun)?(?:\s*,-)?",
    re.IGNORECASE,
)
_SCALE = {"rb": 3, "ribu": 3, "jt": 6, "juta": 6, "miliar": 9, "milyar": 9, "triliun": 12}


def _numeric(value: Number) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError("Expected a number or an Indonesian numeric string")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid number") from None
    if not result.is_finite():
        raise ValueError("Number must be finite")
    return result


def parse_number(value: Number) -> Decimal:
    """Read 1.234,50 as Decimal('1234.50'). Reject malformed grouping."""
    if not isinstance(value, str):
        return _numeric(value)
    value = value.strip()
    if not re.fullmatch(rf"[+-]?{_NUMBER}", value):
        raise ValueError("Expected Indonesian notation such as 1.234,56")
    return Decimal(value.replace(".", "").replace(",", "."))


def parse_machine_number(value: Number) -> Decimal:
    """Read an ungrouped, dot-decimal value; never infer locale or scale.

    Text must use fixed-point decimal syntax (no grouping, units, or
    exponent). This is the canonical numeric format written by clean_csv.
    Numeric Python values retain the same semantics as parse_number.
    """
    if not isinstance(value, str):
        return _numeric(value)
    value = value.strip()
    if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("Expected an ungrouped machine decimal such as 1234.56")
    return Decimal(value)


def parse_rupiah(value: Number) -> Decimal:
    """Read IDR amounts, including accounting parentheses and local multipliers."""
    if not isinstance(value, str):
        return _numeric(value)
    value = value.strip()
    accounting = value.startswith("(") and value.endswith(")")
    if accounting:
        value = value[1:-1].strip()
    match = _AMOUNT.fullmatch(value)
    if not match:
        raise ValueError("Invalid rupiah amount")
    signs = match["pre"] + match["post"]
    if len(signs) > 1 or (accounting and signs):
        raise ValueError("Conflicting signs")
    if value.endswith(",-") and ("," in match["amount"] or match["scale"]):
        raise ValueError("Use ,- only after whole rupiah")
    number = parse_number(match["amount"])
    if match["scale"]:
        # Change the exponent without rounding long input to the global precision.
        parts = number.as_tuple()
        number = Decimal((0, parts.digits, int(parts.exponent) + _SCALE[match["scale"].lower()]))
        if int(number.as_tuple().exponent) > 0:
            number = Decimal(int(number))
    return number.copy_negate() if signs == "-" or accounting else number


def parse_percent(value: str) -> Decimal:
    """Convert a percentage with an explicit percent sign to a fraction."""
    if not isinstance(value, str) or not value.strip().endswith("%"):
        raise ValueError("Expected a trailing %")
    number = parse_number(value.strip()[:-1])
    parts = number.as_tuple()
    return Decimal((parts.sign, parts.digits, int(parts.exponent) - 2))


def format_number(value: Number, *, decimals: int = 2) -> str:
    """Render a number with local separators, rounding ties away from zero."""
    if type(decimals) is not int or not 0 <= decimals <= 20:
        raise ValueError("decimals must be an integer from 0 to 20")
    number = parse_number(value)
    if number.adjusted() > 10000:
        raise ValueError("Number too large to format")
    with localcontext() as ctx:
        ctx.prec = max(28, number.adjusted() + decimals + 3)
        rounded = number.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    if not rounded:
        rounded = rounded.copy_abs()
    return f"{rounded:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def format_rupiah(value: Number, *, decimals: int = 0) -> str:
    """Format a numeric value or Indonesian rupiah string as Rp1.234."""
    formatted = format_number(parse_rupiah(value), decimals=decimals)
    return "-Rp" + formatted[1:] if formatted.startswith("-") else "Rp" + formatted
