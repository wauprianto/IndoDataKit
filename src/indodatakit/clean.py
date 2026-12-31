"""Convenience functions used by Python, CSV, pandas and the CLI."""

from collections.abc import Callable
from types import MappingProxyType
from typing import Any

from .address import normalize_address as address
from .currency import parse_number as number, parse_percent as percent, parse_rupiah as currency
from .dates import parse_date, parse_datetime
from .phone import normalize_phone as phone
from .privacy import mask_email, mask_nik, mask_phone, redact
from .region import convert_code, normalize_province as province, normalize_regency as regency
from .text import clean_text as text, normalize_yes_no as yes_no
from .validation import is_valid_postal_code


def date(value: str) -> str:
    """Return YYYY-MM-DD. Use dates.parse_date for a date object."""
    return parse_date(value).isoformat()


def datetime(value: str) -> str:
    return parse_datetime(value).isoformat()


def postal_code(value: str) -> str:
    if not is_valid_postal_code(value):
        raise ValueError("Expected a five-digit postal code")
    return value.strip()


def bps_to_kemendagri(value: str) -> str:
    return convert_code(value, source="bps", target="kemendagri")


def kemendagri_to_bps(value: str) -> str:
    return convert_code(value, source="kemendagri", target="bps")


RULES: MappingProxyType[str, Callable[[Any], Any]] = MappingProxyType({
    "currency": currency, "number": number, "percent": percent,
    "date": date, "datetime": datetime, "phone": phone, "postal_code": postal_code,
    "address": address, "province": province, "regency": regency, "text": text, "yes_no": yes_no,
    "mask_email": mask_email, "mask_phone": mask_phone, "mask_nik": mask_nik,
    "redact": redact,
    "bps_to_kemendagri": bps_to_kemendagri, "kemendagri_to_bps": kemendagri_to_bps,
})
