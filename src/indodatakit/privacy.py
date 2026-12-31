"""Display masks and full redaction for structured columns."""

from .phone import normalize_phone
from .validation import is_valid_email, is_valid_nik


def mask_phone(value: str) -> str:
    number = normalize_phone(value)
    return "+62" + "*" * (len(number) - 7) + number[-4:]


def mask_nik(value: str) -> str:
    if not is_valid_nik(value):
        raise ValueError("Invalid NIK structure")
    return "*" * 12 + value[-4:]


def mask_email(value: str) -> str:
    if not is_valid_email(value):
        raise ValueError("Invalid email format")
    local, domain = value.split("@")
    return (local[0] if len(local) > 1 else "") + "***@" + domain


def redact(value: object) -> str:
    """Suppress the entire value, leaving no identifying fragments.

    Table cleaners preserve missing cells separately. Redaction of one
    column does not anonymize remaining columns or the dataset as a whole.
    """
    return "[REDACTED]"
