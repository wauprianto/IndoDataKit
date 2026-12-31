"""Read packaged UTF-8 datasets without a network connection."""

import csv
from io import StringIO, TextIOWrapper
from importlib.resources import files
from collections.abc import Iterator
from hashlib import sha256
import re

NAMES = ("provinces", "regencies", "districts", "villages", "crosswalk", "holidays", "sample",
         "village_label_corrections")

# These values identify a reviewed, exact four-record change, not a rolling
# replacement of the underlying 2025 data.
R1_VILLAGES_SHA256 = "d97b37b85fdc9bf065d21df94628787af8ce8381dd831ed15ab168a441f87184"
R2_VILLAGES_SHA256 = "10007e72e61b63e314370c1eb2f15d6b360aa9149a77b6bde84b3daa9911fee1"
CORRECTIONS_SHA256 = "ee3bfb6c1cefb0f6ec6b3f292cfdea72acb00d6e88cf053d8bd05f0b1b92184a"


def _corrections(raw: bytes) -> list[dict[str, str]]:
    """Verify the correction ledger before using its historical aliases."""
    if sha256(raw).hexdigest() != CORRECTIONS_SHA256:
        raise ValueError("Village corrections checksum mismatch")
    reader = csv.DictReader(StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if reader.fieldnames != ["id", "previous_name", "canonical_name", "source_pdf_page"]:
        raise ValueError("Unexpected village correction columns")
    records = list(reader)
    if len(records) != 4 or len({row["id"] for row in records}) != 4:
        raise ValueError("Expected four unique village label corrections")
    for row in records:
        code, before, after, page = (
            row["id"], row["previous_name"], row["canonical_name"], row["source_pdf_page"]
        )
        if (not re.fullmatch(r"[0-9]{10}", code) or not before.strip() or not after.strip()
                or before == after or not re.fullmatch(r"[0-9]{1,4}", page)
                or not 1 <= int(page) <= 4413):
            raise ValueError("Invalid village correction")
    return records


def _read_correction_bytes() -> bytes:
    return files("indodatakit").joinpath("data").joinpath("village_label_corrections.csv").read_bytes()


def village_label_corrections() -> list[dict[str, str]]:
    """Return fresh copies of the four verified historical label aliases."""
    return _corrections(_read_correction_bytes())


def _restore_r1_villages(raw: bytes, correction_bytes: bytes) -> bytes:
    if sha256(raw).hexdigest() != R2_VILLAGES_SHA256:
        raise ValueError("Current village snapshot checksum mismatch")
    for row in _corrections(correction_bytes):
        code = row["id"]
        prefix = f"{code},{code[:6]},"
        current = (prefix + row["canonical_name"] + "\n").encode("utf-8")
        historical = (prefix + row["previous_name"] + "\n").encode("utf-8")
        if raw.count(current) != 1:
            raise ValueError("Corrected village label does not match the ledger")
        raw = raw.replace(current, historical, 1)
    if sha256(raw).hexdigest() != R1_VILLAGES_SHA256:
        raise ValueError("Historical village snapshot checksum mismatch")
    return raw


def rows(name: str) -> Iterator[dict[str, str]]:
    """Yield fresh dictionaries with string IDs. No implicit type inference."""
    if name not in NAMES:
        raise ValueError(f"Choose a dataset from {', '.join(NAMES)}")
    resource = files("indodatakit").joinpath("data").joinpath(name + ".csv")
    # Traversable.open() only standardizes binary mode and encoding; wrapping
    # explicitly preserves CSV newlines on all resource implementations.
    with TextIOWrapper(resource.open("rb"), encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def load(name: str) -> list[dict[str, str]]:
    return list(rows(name))
