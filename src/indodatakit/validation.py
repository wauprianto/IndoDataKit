"""Syntactic checks only. No government, subscriber or mailbox verification."""

from datetime import date
import re

from .phone import is_valid_phone

__all__ = ["is_valid_nik", "is_valid_phone", "is_valid_postal_code", "is_valid_email"]


def is_valid_postal_code(value: str) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]{4}", value.strip()))


def is_valid_email(value: str) -> bool:
    """Conservative common-address screening, not an RFC parser."""
    if not isinstance(value, str) or len(value) > 254 or value.count("@") != 1:
        return False
    local, host = value.split("@")
    if not 1 <= len(local) <= 64 or local.startswith(".") or local.endswith(".") or ".." in local:
        return False
    return bool(re.fullmatch(r"[a-zA-Z0-9_.'+%\-]+", local)) and "." in host and all(
        re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
        for label in host.split(".")
    )


def is_valid_nik(value: str) -> bool:
    """Screen 16 digits, nonzero region blocks, date shape and nonzero serial.

    Both centuries are possible. No assumption about age or current residence.
    """
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{16}", value):
        return False
    if "00" in (value[:2], value[2:4], value[4:6]) or value[12:] == "0000":
        return False
    day = int(value[6:8])
    if day > 40:
        day -= 40
    try:
        date(2000 + int(value[10:12]), int(value[8:10]), day)
    except ValueError:
        return False
    return True
