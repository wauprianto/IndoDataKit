"""Generative invariants for the public offline toolkit; no private records."""
from __future__ import annotations

import csv
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

try:
    from hypothesis import given, settings, strategies as st
except ModuleNotFoundError as exc:
    if exc.name == "hypothesis":
        raise unittest.SkipTest("Install the development extra for property tests") from exc
    raise

from indodatakit import (
    clean_csv,
    clean_records,
    format_date,
    format_number,
    parse_date,
    parse_number,
    parse_percent,
)
from indodatakit import holidays, region
from indodatakit.datasets import rows

# Stable, bounded inputs on CI. Minimized examples are shown in failures.
PROPERTY = settings(max_examples=100, deadline=None, derandomize=True)
VALUES = st.decimals(
    min_value=Decimal("-1000000000000"),
    max_value=Decimal("1000000000000"),
    allow_nan=False,
    allow_infinity=False,
    places=6,
)
PAIRS = tuple((row["bps"], row["kemendagri"]) for row in rows("crosswalk"))


class OfflineProperties(unittest.TestCase):
    @PROPERTY
    @given(value=VALUES, decimals=st.integers(0, 6))
    def test_numeric_local_round_trip(self, value: Decimal, decimals: int) -> None:
        quantum = Decimal(1).scaleb(-decimals)
        expected = value.quantize(quantum, rounding=ROUND_HALF_UP)
        self.assertEqual(parse_number(format_number(value, decimals=decimals)), expected)

    @PROPERTY
    @given(value=VALUES)
    def test_percentage_exact(self, value: Decimal) -> None:
        self.assertEqual(parse_percent(format_number(value, decimals=6) + "%"),
                         value / Decimal(100))

    @PROPERTY
    @given(day=st.dates(min_value=date(1900, 1, 1), max_value=date(2100, 12, 31)),
           weekday=st.booleans())
    def test_date_round_trip(self, day: date, weekday: bool) -> None:
        self.assertEqual(parse_date(format_date(day, weekday=weekday)), day)
        self.assertEqual(parse_date(day.isoformat()), day)

    @PROPERTY
    @given(start=st.dates(min_value=date(2026, 1, 1), max_value=date(2027, 12, 31)),
           days=st.integers(0, 60), include_leave=st.booleans())
    def test_business_day_interval(self, start: date, days: int,
                                   include_leave: bool) -> None:
        end = min(start + timedelta(days=days), date(2028, 1, 1))
        excluded = {h.date for y in (2026, 2027) for h in holidays.calendar(
            y, include_leave=include_leave)}
        expected = sum(day.weekday() < 5 and day not in excluded
                       for i in range((end - start).days)
                       for day in (start + timedelta(days=i),))
        self.assertEqual(holidays.business_days(start, end, include_leave=include_leave),
                         expected)

    @PROPERTY
    @given(pair=st.sampled_from(PAIRS))
    def test_crosswalk_round_trip(self, pair: tuple[str, str]) -> None:
        bps, kemendagri = pair
        self.assertEqual(region.convert_code(bps, source="bps", target="kemendagri"),
                         kemendagri)
        self.assertEqual(region.convert_code(kemendagri, source="kemendagri", target="bps"),
                         bps)

    @settings(max_examples=40, deadline=None, derandomize=True)
    @given(values=st.lists(st.one_of(VALUES.map(lambda v: format_number(v, decimals=6)),
                                  st.sampled_from(["", " ", "invalid", "1.234.5"])),
                          min_size=1, max_size=30))
    def test_csv_stream_matches_in_memory(self, values: list[str]) -> None:
        records = [{"amount": amount, "id": str(i)} for i, amount in enumerate(values)]
        schema = {"amount": "number"}
        cleaned, expected = clean_records(records, schema, errors="coerce")
        with TemporaryDirectory() as directory:
            source = Path(directory) / "source.csv"
            target = Path(directory) / "clean.csv"
            with source.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=["amount", "id"], delimiter=";")
                writer.writeheader()
                writer.writerows(records)
            actual = clean_csv(source, target, schema, delimiter=";", errors="coerce")
            self.assertEqual(actual.as_dict(), expected.as_dict())
            with target.open(newline="", encoding="utf-8") as stream:
                result = list(csv.DictReader(stream, delimiter=";"))
            self.assertEqual(result, [
                {"amount": "" if record["amount"] is None else format(record["amount"], "f"),
                 "id": record["id"]} for record in cleaned
            ])
