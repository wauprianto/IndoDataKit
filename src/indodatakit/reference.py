"""Offline provenance and structural audit of the bundled reference snapshot."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
from importlib.resources import files
import re
from typing import Any

from .datasets import rows

SNAPSHOT = "indodatakit-regions-2025-r1"
UPSTREAM = "https://github.com/prodhokter/dataset-wilayah-indonesia/tree/6c3b0fab94d4600cf33a428753d8df5cbe592b75/clean"
CROSSWALK_SOURCES = (
    "https://sirusa.bps.go.id/metadata/variabel/b3cc6636-8cf9-9c1c-6be4-d37e22fc02f0",
    "https://sirusa.bps.go.id/sirusa/variabel/254eccfd-9d13-c7be-d0ef-1643895fa10e",
    "https://www.bps.go.id/id/publication/2024/10/01/a0ce996786e332d81a43d95f/construction-cost-index-province-and-regency-municipality-2024.html",
)
# Provenance and counts are frozen intentionally. Changing any reference bytes
# must be an explicit source review, not an automatic checksum refresh.
_HASHES = {
    "sample": "55746a560ce9c2d2d630ff2f364461023eca1e9860bb4a36d797c4eb52b606ef",
    "provinces": "44526346cd05cb64a502336ae81a34ebb782f61f603b0ce051c34c94f58e1fbd",
    "regencies": "b5d59362e312b490cd96aad0236d20cb10684b0af7cabef94cf5b7589cc0a2a8",
    "districts": "7508ac29b2934d4c094b96988d696a03779792ecd221245ae0cf4ff293567868",
    "villages": "d97b37b85fdc9bf065d21df94628787af8ce8381dd831ed15ab168a441f87184",
    "crosswalk": "b468fd1716e42e116d5e200a6cc7655c475dd3d2bad3aec626598e8ac4c05261",
    "holidays": "ee6b14a70da1dc26ea039c3a93b3a5682ea6094f675242b1f6c9267edef26d68",
}
_LEVELS = (
    ("provinces", 38, 2, None),
    ("regencies", 514, 4, "province_id"),
    ("districts", 7285, 6, "regency_id"),
    ("villages", 83762, 10, "district_id"),
)


def dataset_info(name: str) -> dict[str, Any]:
    """Describe the pinned snapshot, not the most recent official records."""
    if not isinstance(name, str) or name not in _HASHES:
        raise ValueError("Unknown dataset")
    result: dict[str, Any] = {"name": name, "sha256": _HASHES[name]}
    levels = {key: (count, width, parent) for key, count, width, parent in _LEVELS}
    if name in levels:
        count, width, parent = levels[name]
        result.update(snapshot=SNAPSHOT, vintage="2025", rows=count, code_width=width,
                      parent_column=parent, sources=[UPSTREAM])
    elif name == "crosswalk":
        result.update(snapshot=SNAPSHOT, vintage="mixed: SIRUSA classifications and IKK 2024",
                      rows=552, sources=list(CROSSWALK_SOURCES),
                      supported_levels=["province", "regency"], official=False)
    elif name == "holidays":
        result.update(vintage="2026–2027 national calendar snapshot", rows=51,
                      sources=["https://www.kemenkopmk.go.id/"])
    else:
        result.update(vintage="synthetic", rows=4, sources=[])
    return result


def _code(value: Any, width: int) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(rf"[0-9]{{{width}}}", value))


def audit_regions() -> dict[str, Any]:
    """Verify bytes, counts, hierarchy and complete two-level crosswalk.

    Homonymous names are counted as ambiguities, not corruption. The audit
    establishes internal consistency only: it does not certify official
    boundaries or the current BPS/Kemendagri relationship.
    """
    issues: Counter[str] = Counter()
    levels: dict[str, Any] = {}
    parents: set[str] = set()
    mapped_expected: set[str] = set()
    names: dict[str, int] = {}
    resources = files("indodatakit").joinpath("data")
    for name in [level[0] for level in _LEVELS] + ["crosswalk"]:
        actual = sha256(resources.joinpath(name + ".csv").read_bytes()).hexdigest()
        if actual != _HASHES[name]:
            issues[f"{name}.checksum"] += 1
    for name, expected, width, parent_col in _LEVELS:
        ids: set[str] = set()
        labels: Counter[tuple[str, str]] = Counter()
        count = 0
        for row in rows(name):
            count += 1
            identifier, label = row.get("id"), row.get("name")
            parent = row.get(parent_col) if parent_col else ""
            if not _code(identifier, width):
                issues[f"{name}.invalid_code"] += 1
                continue
            if identifier in ids:
                issues[f"{name}.duplicate_code"] += 1
            ids.add(identifier)
            if not isinstance(label, str) or not label.strip():
                issues[f"{name}.invalid_name"] += 1
            elif isinstance(parent, str):
                labels[(parent, " ".join(label.casefold().split()))] += 1
            if parent_col and (not isinstance(parent, str) or parent not in parents
                               or not identifier.startswith(parent)):
                issues[f"{name}.invalid_parent"] += 1
        if count != expected:
            issues[f"{name}.row_count"] += 1
        if name in ("provinces", "regencies"):
            mapped_expected.update(ids)
        names[name] = sum(n > 1 for n in labels.values())
        levels[name] = {"rows": count, "unique_codes": len(ids),
                        "expected_rows": expected, "ambiguous_name_groups": names[name]}
        parents = ids
    pairs: dict[str, str] = {}
    bps_ids: set[str] = set()
    pair_count = 0
    for row in rows("crosswalk"):
        pair_count += 1
        kem, bps = row.get("kemendagri"), row.get("bps")
        if (not isinstance(kem, str) or kem not in mapped_expected
                or not _code(bps, len(kem))):
            issues["crosswalk.invalid_pair"] += 1
            continue
        if kem in pairs or bps in bps_ids:
            issues["crosswalk.duplicate_pair"] += 1
        pairs[kem] = bps
        bps_ids.add(bps)
    for kem, bps in pairs.items():
        if len(kem) == 4 and pairs.get(kem[:2]) != bps[:2]:
            issues["crosswalk.parent_mismatch"] += 1
    missing = len(mapped_expected - pairs.keys())
    if missing:
        issues["crosswalk.missing_pairs"] += missing
    if pair_count != 552:
        issues["crosswalk.row_count"] += 1
    return {"snapshot": SNAPSHOT, "valid": not issues, "levels": levels,
            "total_regions": sum(v["rows"] for v in levels.values()),
            "crosswalk": {"rows": pair_count, "unique_kemendagri": len(pairs),
                          "unique_bps": len(bps_ids), "expected_mappings": len(mapped_expected),
                          "missing_mappings": missing, "supported_levels": ["province", "regency"]},
            "issues": dict(sorted(issues.items())),
            "limitations": ["Internal consistency only; not an official or current-year certification.",
                            "BPS district and village mappings are not included."]}
