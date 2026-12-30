"""National holidays and optional collective leave according to published schedules."""

from datetime import date, timedelta
from dataclasses import dataclass
from functools import lru_cache

from .dates import parse_date
from .datasets import rows


@dataclass(frozen=True, slots=True)
class Holiday:
    date: date
    kind: str
    name_id: str
    name_en: str


@lru_cache(maxsize=1)
def _calendar() -> dict[date, Holiday]:
    result = {}
    for row in rows("holidays"):
        day = date.fromisoformat(row["date"])
        result[day] = Holiday(day, row["kind"], row["name_id"], row["name_en"])
    return result


@lru_cache(maxsize=8)
def calendar(year: int, *, include_leave: bool = False) -> tuple[Holiday, ...]:
    """Return a chronological tuple. Raise for years outside the snapshot."""
    days = tuple(v for d, v in _calendar().items()
                 if d.year == year and (include_leave or v.kind == "national"))
    if not days:
        raise ValueError("Calendar coverage is 2026–2027")
    return days


def is_holiday(value: str | date, *, include_leave: bool = False) -> bool:
    day = parse_date(value)
    calendar(day.year)
    item = _calendar().get(day)
    return bool(item and (include_leave or item.kind == "national"))


def is_business_day(value: str | date, *, include_leave: bool = False) -> bool:
    day = parse_date(value)
    return not is_holiday(day, include_leave=include_leave) and day.weekday() < 5


def business_days(start: str | date, end: str | date, *, include_leave: bool = False) -> int:
    """Count working days on [start, end), assuming a Monday–Friday week."""
    left, right = parse_date(start), parse_date(end)
    if right < left:
        raise ValueError("end precedes start")
    # Validate covered days before iterating, including an empty interval.
    calendar(left.year)
    if right > left:
        calendar((right - timedelta(days=1)).year)
    return sum(is_business_day(left + timedelta(days=i), include_leave=include_leave)
               for i in range((right - left).days))
