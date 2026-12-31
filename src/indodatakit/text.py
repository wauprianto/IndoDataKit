"""Conservative Unicode, whitespace and Indonesian text utilities."""

import re
import unicodedata


def clean_text(value: str, *, lowercase: bool = False, remove_urls: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected text")
    text = unicodedata.normalize("NFC", value).replace("\ufeff", "").replace("\u200b", "")
    if remove_urls:
        text = re.sub(r"(?i)\b(?:https?://|www\.)\S+", " ", text)
    text = " ".join(text.split())
    return text.casefold() if lowercase else text


def tokenize(value: str) -> list[str]:
    """Keep reduplications such as anak-anak as one token."""
    return re.findall(r"[^\W_]+(?:[-'’][^\W_]+)*", clean_text(value, lowercase=True))


def normalize_yes_no(value: str | bool | int) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if not isinstance(value, str):
        raise ValueError("Unknown binary answer")
    answer = clean_text(value, lowercase=True)
    if answer in {"ya", "iya", "y", "yes", "true", "benar", "1"}:
        return True
    if answer in {"tidak", "tdk", "t", "no", "n", "false", "salah", "0"}:
        return False
    raise ValueError("Unknown binary answer")
