"""Normalize labels without guessing a location or changing proper names."""

from dataclasses import dataclass
import re

from .text import clean_text

_LABELS = {
    "jl": "Jalan", "jln": "Jalan", "gg": "Gang", "no": "Nomor",
    "kec": "Kecamatan", "kel": "Kelurahan", "kab": "Kabupaten",
    "prov": "Provinsi", "ds": "Desa", "blok": "Blok", "komp": "Kompleks",
}
_LABEL_PATTERN = re.compile(r"(?<!\w)(" + "|".join(_LABELS) + r")(?:\.\s*|\s+|(?=[0-9]))", re.I)
_PAIR = re.compile(r"\bRT\s*\.?\s*([0-9]{1,3})\s*(?:/\s*(?:RW\s*\.?)?|RW\.?)\s*([0-9]{1,3})\b", re.I)
_SINGLE = re.compile(r"\b(RT|RW)\s*\.?\s*([0-9]{1,3})\b", re.I)


@dataclass(frozen=True, slots=True)
class Address:
    normalized: str
    rt: str | None
    rw: str | None
    postal_code: str | None


def normalize_address(value: str) -> str:
    text = clean_text(value)
    if not text:
        raise ValueError("Expected an address")
    text = _LABEL_PATTERN.sub(lambda m: _LABELS[m[1].casefold()] + " ", text)
    text = _PAIR.sub(lambda m: f"RT {m[1].zfill(3)} RW {m[2].zfill(3)}", text)
    text = _SINGLE.sub(lambda m: f"{m[1].upper()} {m[2].zfill(3)}", text)
    return re.sub(r"\s*,\s*", ", ", text).strip()


def parse_address(value: str) -> Address:
    text = normalize_address(value)
    rt = re.search(r"\bRT ([0-9]{3})\b", text)
    rw = re.search(r"\bRW ([0-9]{3})\b", text)
    postal = re.search(r"(?<!\w)([1-9][0-9]{4})$", text)
    if postal and text[:postal.start()].casefold().rstrip().endswith("nomor"):
        postal = None
    return Address(text, rt[1] if rt else None, rw[1] if rw else None, postal[1] if postal else None)
