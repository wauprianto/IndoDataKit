"""Structural checks for Indonesian mobile and geographic phone numbers."""

import re


def normalize_phone(value: str, *, mobile_only: bool = False) -> str:
    """Normalize an Indonesian phone string to +62. Never infer missing digits."""
    if not isinstance(value, str):
        raise ValueError("Pass phone numbers as strings to preserve leading zeros")
    raw = value.strip()
    if not re.fullmatch(r"\+?[0-9() .-]+", raw):
        raise ValueError("Invalid phone characters")
    raw = re.sub(r"^\(0([2-9][0-9]{1,2})\)", r"0\1", raw)
    raw = re.sub(r"^(\+?62)\s*\(0\)", r"\1", raw)
    raw = re.sub(r"[ .-]", "", raw)
    m = re.fullmatch(r"(?:\+62|62|0)([2-9][0-9]+)", raw)
    if not m:
        raise ValueError("Expected prefix 0, 62 or +62")
    national = m[1]
    if national.startswith("8"):
        valid = re.fullmatch(r"8[1-9][0-9]{7,10}", national) is not None
    else:
        valid = not mobile_only and re.fullmatch(r"[2-79][0-9]{7,10}", national) is not None
    if not valid:
        raise ValueError("Unsupported Indonesian phone format or length")
    return "+62" + national


def is_valid_phone(value: str, *, mobile_only: bool = False) -> bool:
    try:
        normalize_phone(value, mobile_only=mobile_only)
    except ValueError:
        return False
    return True


def local_phone(value: str) -> str:
    return "0" + normalize_phone(value)[3:]
