"""Versioned Indonesian regions. A numeric code always needs a code system."""

from dataclasses import dataclass
from functools import lru_cache
import re

from .datasets import rows, village_label_corrections

_LEVELS = {"province": "provinces", "regency": "regencies", "district": "districts", "village": "villages"}
_LENGTH = dict(zip(_LEVELS, (2, 4, 6, 10)))
_SYSTEMS = ("kemendagri", "bps")
_ALIASES = {
    "11": "nad|nanggroe aceh darussalam|daerah istimewa aceh",
    "12": "sumut|sumatra utara", "13": "sumbar|sumatra barat",
    "16": "sumsel|sumatra selatan", "19": "babel|bangka belitung|kep bangka belitung",
    "21": "kepri|kep riau", "31": "jakarta|dki|dki jakarta|dk jakarta|daerah khusus jakarta",
    "32": "jabar|west java", "33": "jateng|central java",
    "34": "jogja|diy|di yogyakarta|yogyakarta|jogjakarta|yogya",
    "35": "jatim|east java", "52": "ntb", "53": "ntt",
    "61": "kalbar", "62": "kalteng", "63": "kalsel", "64": "kaltim", "65": "kaltara",
    "71": "sulut", "72": "sulteng", "73": "sulsel", "74": "sultra", "76": "sulbar",
    "82": "malut", "92": "pabar", "96": "pbd",
    "1212": "toba samosir", "1277": "padang sidempuan",
    "3171": "jakpus", "3172": "jakut", "3173": "jakbar", "3174": "jaksel", "3175": "jaktim",
    "3674": "tangsel", "6411": "mahakam hulu", "7109": "sitaro|siau tagulandang biaro",
}


class AmbiguousRegionError(ValueError):
    """An exact name matched multiple records. Inspect candidates before joining."""

    def __init__(self, candidates: tuple["Region", ...]):
        self.candidates = candidates
        super().__init__(f"{len(candidates)} regions match. Specify the type, parent or code.")


@dataclass(frozen=True, slots=True)
class Region:
    name: str
    level: str
    kemendagri: str
    bps: str | None
    parent_id: str | None

    def code(self, system: str) -> str:
        if system not in _SYSTEMS:
            raise ValueError("Choose kemendagri or bps")
        if system == "kemendagri":
            return self.kemendagri
        if self.bps is None:
            raise ValueError("BPS mappings cover provinces and regencies/cities only")
        return self.bps


def _check_level(level: str) -> None:
    if level not in _LEVELS:
        raise ValueError(f"Choose a level from {', '.join(_LEVELS)}")


@lru_cache(maxsize=1)
def _crosswalk() -> dict[str, str]:
    return {row["kemendagri"]: row["bps"] for row in rows("crosswalk")}


@lru_cache(maxsize=4)
def _index(level: str) -> dict[str, Region]:
    _check_level(level)
    codes = _crosswalk()
    parent_length = {2: 0, 4: 2, 6: 4, 10: 6}[_LENGTH[level]]
    return {
        r["id"]: Region(r["name"], level, r["id"], codes.get(r["id"]), r["id"][:parent_length] or None)
        for r in rows(_LEVELS[level])
    }


@lru_cache(maxsize=1)
def _bps_index() -> dict[str, Region]:
    return {r.code("bps"): r for level in ("province", "regency") for r in _index(level).values()}


def by_code(code: str, *, system: str) -> Region:
    """Look up a compact code, or a dotted Kemendagri code such as 32.73."""
    if not isinstance(code, str) or system not in _SYSTEMS:
        raise ValueError("Use a string code and specify kemendagri or bps")
    code = code.strip()
    if system == "kemendagri" and re.fullmatch(r"[0-9]{2}\.[0-9]{2}(?:\.[0-9]{2}(?:\.[0-9]{4})?)?", code):
        code = code.replace(".", "")
    if not code.isascii() or not code.isdigit():
        raise ValueError("Invalid region code")
    if system == "bps":
        record = _bps_index().get(code)
    else:
        level = next((key for key, n in _LENGTH.items() if n == len(code)), None)
        record = _index(level).get(code) if level else None
    if record is None:
        raise ValueError("Unknown code or unsupported level for this system")
    return record


def convert_code(code: str, *, source: str, target: str) -> str:
    return by_code(code, system=source).code(target)


def _slug(name: str) -> str:
    return re.sub(r"[\s.,'’\-]+", "", name.casefold())


@lru_cache(maxsize=1)
def _historical_village_aliases() -> dict[str, str]:
    # Match each ledger entry to the exact canonical record. Do not silently
    # attach a historical name to a missing code or a different current name.
    aliases: dict[str, str] = {}
    for correction in village_label_corrections():
        code = correction["id"]
        record = _index("village").get(code)
        if record is None or record.name != correction["canonical_name"]:
            raise ValueError("Village label correction does not match the index")
        aliases[code] = correction["previous_name"]
    return aliases


def _keys(r: Region) -> set[str]:
    name = r.name.casefold().replace(" administrasi ", " ")
    keys = {_slug(name), _slug(r.name)}
    if r.level == "regency":
        keys.add(_slug(name.partition(" ")[2]))
    if r.kemendagri in _ALIASES:
        keys.update(_slug(alias) for alias in _ALIASES[r.kemendagri].split("|"))
    if r.level == "village" and (alias := _historical_village_aliases().get(r.kemendagri)):
        keys.add(_slug(alias))
    return keys


@lru_cache(maxsize=4)
def _names(level: str) -> dict[str, list[Region]]:
    names: dict[str, list[Region]] = {}
    for r in _index(level).values():
        for key in _keys(r):
            names.setdefault(key, []).append(r)
    return names


def _query(name: str, level: str) -> tuple[str, str]:
    _check_level(level)
    if not isinstance(name, str):
        raise ValueError("Expected a region name")
    name = " ".join(name.casefold().split())
    patterns = {
        "province": r"^(?:provinsi|prov)\.?\s+",
        "regency": r"^(kabupaten|kab|kota)\.?(?:\s+(?:administrasi|adm)\.?)?\s+",
        "district": r"^(?:kecamatan|kec|distrik)\.?\s+",
        "village": r"^(?:kelurahan|kel|desa)\.?\s+",
    }
    prefix = ""
    if m := re.match(patterns[level], name):
        if level == "regency":
            prefix = "Kota " if m[1] == "kota" else "Kabupaten "
        name = name[m.end():]
    key = _slug(name)
    if not key:
        raise ValueError("Missing region name")
    return key, prefix


def search(name: str, *, level: str, parent: Region | None = None, partial: bool = False) -> list[Region]:
    """Return all matching names. An optional parent can be any ancestor."""
    key, prefix = _query(name, level)
    if parent is not None and (not isinstance(parent, Region) or len(parent.kemendagri) >= _LENGTH[level]):
        raise ValueError("parent must be a region at a higher level")
    index = _names(level)
    # "Desa" can be part of a village's proper name, as in Desa Baru.
    keys = {key, _slug(name)} if level == "village" else {key}
    if partial:
        found = {r for label, items in index.items() if any(k in label for k in keys) for r in items}
        candidates = sorted(found, key=lambda x: x.kemendagri)
    else:
        candidates = index.get(key, [])
        if len(keys) > 1:
            candidates = sorted({r for k in keys for r in index.get(k, [])}, key=lambda x: x.kemendagri)
    return [r for r in candidates if r.name.startswith(prefix)
            and (parent is None or r.kemendagri.startswith(parent.kemendagri))]


def resolve(name: str, *, level: str, parent: Region | None = None) -> Region:
    """Resolve only a unique exact name or curated alias."""
    matches = search(name, level=level, parent=parent)
    if not matches:
        raise ValueError("Unknown region name")
    if len(matches) > 1:
        raise AmbiguousRegionError(tuple(matches))
    return matches[0]


def normalize_province(name: str) -> str:
    return resolve(name, level="province").name


def normalize_regency(name: str, *, province: str | None = None) -> str:
    parent = resolve(province, level="province") if province is not None else None
    return resolve(name, level="regency", parent=parent).name


@lru_cache(maxsize=3)
def _children_index(level: str) -> dict[str, tuple[Region, ...]]:
    grouped: dict[str, list[Region]] = {}
    for record in _index(level).values():
        if record.parent_id is not None:
            grouped.setdefault(record.parent_id, []).append(record)
    return {parent: tuple(records) for parent, records in grouped.items()}


def children(parent: Region | None = None) -> list[Region]:
    """List provinces, or all immediate children of a region."""
    if parent is None:
        return list(_index("province").values())
    levels = list(_LEVELS)
    if parent.level == "village":
        return []
    level = levels[levels.index(parent.level) + 1]
    return list(_children_index(level).get(parent.kemendagri, ()))


def lineage(region: Region) -> list[Region]:
    """Return the province-to-record path, including the supplied record."""
    path = [region]
    while path[-1].parent_id:
        path.append(by_code(path[-1].parent_id, system="kemendagri"))
    return path[::-1]
