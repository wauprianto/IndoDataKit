"""Read packaged UTF-8 datasets without a network connection."""

import csv
from io import TextIOWrapper
from importlib.resources import files
from collections.abc import Iterator

NAMES = ("provinces", "regencies", "districts", "villages", "crosswalk", "holidays", "sample")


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
