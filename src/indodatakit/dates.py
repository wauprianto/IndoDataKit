"""Indonesian date parsing independent of OS locale and timezone databases."""

from datetime import date, datetime, timedelta, timezone
import re

MONTHS = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)
DAYS = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_MONTHS = {key.casefold(): i for i, m in enumerate(MONTHS, 1) for key in (m, m[:3])}
_MONTHS.update({"pebruari": 2, "agt": 8, "ags": 8, "sept": 9, "nopember": 11})
_ZONES = {name: timezone(timedelta(hours=i), name) for i, name in enumerate(("WIB", "WITA", "WIT"), 7)}
_DAY = re.compile(r"^(" + "|".join(DAYS) + r")(?:,\s*|\s+)", re.I)


def parse_date(value: str | date) -> date:
    """Read day-first or ISO dates. A supplied weekday must agree."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValueError("Expected an Indonesian or ISO date")
    raw = " ".join(value.split()).casefold().replace("jum'at", "jumat")
    day = _DAY.match(raw)
    if day:
        raw = raw[day.end():]
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        result = date.fromisoformat(raw)
    elif m := re.fullmatch(r"([0-9]{1,2})([./-])([0-9]{1,2})\2([0-9]{4})", raw):
        result = date(int(m[4]), int(m[3]), int(m[1]))
    elif m := re.fullmatch(r"([0-9]{1,2})[ -]([a-z]+)\.?[ -]([0-9]{4})", raw):
        month = _MONTHS.get(m[2])
        if not month:
            raise ValueError("Unknown Indonesian month")
        result = date(int(m[3]), month, int(m[1]))
    else:
        raise ValueError("Use DD/MM/YYYY, D month YYYY or YYYY-MM-DD")
    if day and DAYS[result.weekday()].casefold() != day[1].casefold():
        raise ValueError("Weekday does not match the date")
    return result


def format_date(value: str | date, *, weekday: bool = False) -> str:
    parsed = parse_date(value)
    prefix = DAYS[parsed.weekday()] + ", " if weekday else ""
    return f"{prefix}{parsed.day} {MONTHS[parsed.month - 1]} {parsed.year:04d}"


def parse_datetime(value: str) -> datetime:
    """Parse a date and 24-hour clock with an explicit WIB, WITA or WIT."""
    if not isinstance(value, str):
        raise ValueError("Expected date, time and zone")
    m = re.fullmatch(
        r"(.+?)\s+(?:pukul\s+)?([0-9]{1,2})([.:])([0-9]{2})(?:\3([0-9]{2}))?\s+(WIB|WITA|WIT)",
        value.strip(), re.I,
    )
    if not m:
        raise ValueError("Expected a date followed by HH:MM[:SS] WIB, WITA or WIT")
    return datetime.combine(parse_date(m[1]), datetime.min.time(), tzinfo=_ZONES[m[6].upper()]).replace(
        hour=int(m[2]), minute=int(m[4]), second=int(m[5] or 0)
    )
