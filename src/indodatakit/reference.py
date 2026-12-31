"""Offline provenance and structural audit of the bundled reference snapshot."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
import csv
from hashlib import sha256
from importlib.resources import files
import io
import json
import os
from pathlib import Path
import re
import stat
from typing import Any, TypeGuard
from urllib.parse import parse_qsl, urlsplit

from .datasets import (
    CORRECTIONS_SHA256,
    R1_VILLAGES_SHA256,
    R2_VILLAGES_SHA256,
    _restore_r1_villages,
    rows,
)
from .region import _slug

HISTORICAL_SNAPSHOT = "indodatakit-regions-2025-r1"
SNAPSHOT = "indodatakit-regions-2025-r2"
UPSTREAM = "https://github.com/prodhokter/dataset-wilayah-indonesia/tree/6c3b0fab94d4600cf33a428753d8df5cbe592b75/clean"
KEMENDAGRI_SOURCE = "https://peraturan.bpk.go.id/Details/322942/keputusan-mendagri-no-nomor-30022-2138-tahun"
KEMENDAGRI_SOURCE_SHA256 = "ac13b5a57358fcec0503429bb06b2d6b4e5572f65fd0162979b87a79863b1de6"
KEMENDAGRI_AMENDMENT = "https://peraturan.bpk.go.id/Details/322912/keputusan-mendagri-no-30022-2430-tahun-2025"
BPS_2026_SOURCE = (
    "https://jdih.bps.go.id/public/dokumen-hukum/eyJpdiI6IlIwSmpPNVhpRm0vZVVDdkl1aHJEd3c9PSIs"
    "InZhbHVlIjoiQnRWcEtLQUVuZXl3WHlidDFMWlE1QT09IiwibWFjIjoiYjYwMWVlMTYxZWVkZTlhYmQ4Yjg5"
    "YmI4MjI0ZDNkNjM0NTIzMDE3MzM0YmZmODk1M2E0MGE0MzFiNzllZmIwZCIsInRhZyI6IiJ9"
)
BPS_2026_SOURCE_SHA256 = "4617e27e4cbcab19d5470728d5ad129389fbd288cce7f5fc9bd44643203c475c"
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
    "villages": R2_VILLAGES_SHA256,
    "village_label_corrections": CORRECTIONS_SHA256,
    "crosswalk": "b468fd1716e42e116d5e200a6cc7655c475dd3d2bad3aec626598e8ac4c05261",
    "holidays": "ee6b14a70da1dc26ea039c3a93b3a5682ea6094f675242b1f6c9267edef26d68",
}
_LEVELS = (
    ("provinces", 38, 2, None),
    ("regencies", 514, 4, "province_id"),
    ("districts", 7285, 6, "regency_id"),
    ("villages", 83762, 10, "district_id"),
)


def _check_snapshot(snapshot: str) -> None:
    if not isinstance(snapshot, str) or snapshot not in (SNAPSHOT, HISTORICAL_SNAPSHOT):
        raise ValueError("Unknown bundled snapshot")


def dataset_info(name: str, *, snapshot: str = SNAPSHOT) -> dict[str, Any]:
    """Describe the reviewed packaged datasets, not a current official register."""
    _check_snapshot(snapshot)
    if not isinstance(name, str) or name not in _HASHES:
        raise ValueError("Unknown dataset")
    historical = snapshot == HISTORICAL_SNAPSHOT
    if historical and name == "village_label_corrections":
        raise ValueError("Corrections belong to snapshot r2 only")
    digest = R1_VILLAGES_SHA256 if historical and name == "villages" else _HASHES[name]
    result: dict[str, Any] = {"name": name, "sha256": digest}
    levels = {key: (count, width, parent) for key, count, width, parent in _LEVELS}
    if name in levels:
        count, width, parent = levels[name]
        result.update(snapshot=snapshot, vintage="2025", rows=count, code_width=width,
                      parent_column=parent, sources=[UPSTREAM], official=False,
                      license_note="See DATA_SOURCES.md and bundled upstream MIT notices.")
        if not historical:
            result.update(sources=[UPSTREAM, KEMENDAGRI_SOURCE, KEMENDAGRI_AMENDMENT],
                          reviewed_source_sha256=KEMENDAGRI_SOURCE_SHA256,
                          reviewed_on="2026-12-31", code_match_count=count)
            if name == "villages":
                result.update(derived_from=HISTORICAL_SNAPSHOT,
                              original_sha256=R1_VILLAGES_SHA256,
                              corrected_labels=4, correction_dataset="village_label_corrections",
                              corrections_sha256=CORRECTIONS_SHA256)
    elif name == "crosswalk":
        result.update(snapshot=snapshot, vintage="mixed: SIRUSA classifications and IKK 2024",
                      rows=552, sources=list(CROSSWALK_SOURCES),
                      supported_levels=["province", "regency"], official=False,
                      license_note="Project-maintained; review source terms and BPS attribution.")
        if not historical:
            result.update(vintage="mixed: SIRUSA and IKK 2024; BPS 2025 semester II reference review",
                          sources=[*CROSSWALK_SOURCES, BPS_2026_SOURCE, KEMENDAGRI_SOURCE],
                          reviewed_source_sha256=BPS_2026_SOURCE_SHA256,
                          reviewed_on="2026-12-31",
                          bps_side_code_matches=552, bps_side_label_variants=3)
    elif name == "village_label_corrections":
        result.update(snapshot=SNAPSHOT, vintage="2025 label corrections reviewed 2026-12-31",
                      rows=4, sources=[KEMENDAGRI_SOURCE], official=False,
                      reviewed_source_sha256=KEMENDAGRI_SOURCE_SHA256,
                      derived_from=HISTORICAL_SNAPSHOT,
                      original_sha256=R1_VILLAGES_SHA256,
                      corrected_sha256=R2_VILLAGES_SHA256,
                      license_note="Reviewed factual label corrections; see DATA_SOURCES.md.")
    elif name == "holidays":
        result.update(vintage="2026–2027 national calendar snapshot", rows=51,
                      sources=["https://www.kemenkopmk.go.id/"])
    else:
        result.update(vintage="synthetic", rows=4, sources=[])
    return result


def snapshot_csv_bytes(name: str, *, snapshot: str = SNAPSHOT) -> bytes:
    """Return a verified regional CSV for r1 or r2 without writing anything.

    The original r1 villages CSV is recovered byte-for-byte by reversing the
    four reviewed r2 label edits. Provides exact reproducibility without
    shipping two copies of the large village table.
    """
    _check_snapshot(snapshot)
    if not isinstance(name, str) or name not in _REGIONAL_NAMES:
        raise ValueError("Expected a regional snapshot dataset")
    data = files("indodatakit").joinpath("data")
    raw = data.joinpath(name + ".csv").read_bytes()
    if name == "villages" and snapshot == HISTORICAL_SNAPSHOT:
        raw = _restore_r1_villages(raw, data.joinpath("village_label_corrections.csv").read_bytes())
    if sha256(raw).hexdigest() != dataset_info(name, snapshot=snapshot)["sha256"]:
        raise ValueError(f"{name} snapshot checksum mismatch")
    return raw


def _code(value: Any, width: int) -> TypeGuard[str]:
    return isinstance(value, str) and bool(re.fullmatch(rf"[0-9]{{{width}}}", value))


def audit_regions() -> dict[str, Any]:
    """Verify bytes, counts, hierarchy and complete two-level crosswalk.

    Homonymous and punctuation-normalized names are counted as ambiguities,
    not corruption. This does not certify current official boundaries.
    """
    issues: Counter[str] = Counter()
    resources = files("indodatakit").joinpath("data")
    for name in _REGIONAL_NAMES:
        actual = sha256(resources.joinpath(name + ".csv").read_bytes()).hexdigest()
        if actual != _HASHES[name]:
            issues[f"{name}.checksum"] += 1
    corrections = resources.joinpath("village_label_corrections.csv")
    historical_verified = False
    try:
        correction_bytes = corrections.read_bytes()
        if sha256(correction_bytes).hexdigest() != CORRECTIONS_SHA256:
            issues["village_label_corrections.checksum"] += 1
        else:
            _restore_r1_villages(resources.joinpath("villages.csv").read_bytes(), correction_bytes)
            historical_verified = True
    except (OSError, ValueError, csv.Error):
        issues["village_label_corrections.historical_reconstruction"] += 1
    expected = {name: count for name, count, _, _ in _LEVELS}
    expected["crosswalk"] = 552
    result = _audit_rows(rows, expected, issues)
    return {"snapshot": SNAPSHOT, **result,
            "village_label_corrections": {"rows": 4, "sha256": CORRECTIONS_SHA256,
                                          "original_snapshot": HISTORICAL_SNAPSHOT,
                                          "original_sha256": R1_VILLAGES_SHA256,
                                          "historical_reconstruction_verified": historical_verified},
            "limitations": _limitations()}


_REGIONAL_NAMES = tuple(level[0] for level in _LEVELS) + ("crosswalk",)
_FIELDS = {
    name: ("id", parent, "name") if parent else ("id", "name")
    for name, _, _, parent in _LEVELS
}
_FIELDS["crosswalk"] = ("kemendagri", "bps")
_PARENT_COL = {name: parent for name, _, _, parent in _LEVELS}
_MAX_MANIFEST_BYTES = 1024 * 1024
_MAX_CSV_BYTES = 64 * 1024 * 1024
_MAX_SNAPSHOT_CSV_BYTES = 96 * 1024 * 1024


def _limitations() -> list[str]:
    return [
        "Internal consistency only; not an official or current-year certification.",
        "BPS district and village mappings are not included.",
        "Name collision metrics exclude curated aliases and query prefixes.",
    ]


def _audit_rows(
    read_rows: Callable[[str], Iterable[Mapping[str, Any]]],
    expected: Mapping[str, int],
    issues: Counter[str],
) -> dict[str, Any]:
    levels: dict[str, Any] = {}
    parents: set[str] = set()
    mapped_expected: set[str] = set()
    for name, _, width, parent_col in _LEVELS:
        ids: set[str] = set()
        labels: Counter[tuple[str, str]] = Counter()
        slugs: Counter[tuple[str, str]] = Counter()
        count = 0
        for row in read_rows(name):
            count += 1
            identifier, label = row.get("id"), row.get("name")
            parent = row.get(parent_col) if parent_col else ""
            if not _code(identifier, width):
                issues[f"{name}.invalid_code"] += 1
                continue
            if identifier in ids:
                issues[f"{name}.duplicate_code"] += 1
            ids.add(identifier)
            if not isinstance(label, str) or not label.strip() or not _slug(label):
                issues[f"{name}.invalid_name"] += 1
            elif isinstance(parent, str):
                labels[(parent, " ".join(label.casefold().split()))] += 1
                slugs[(parent, _slug(label))] += 1
            if parent_col and (not isinstance(parent, str) or parent not in parents
                               or not identifier.startswith(parent)):
                issues[f"{name}.invalid_parent"] += 1
        if count != expected[name]:
            issues[f"{name}.row_count"] += 1
        if name in ("provinces", "regencies"):
            mapped_expected.update(ids)
        levels[name] = {
            "rows": count,
            "unique_codes": len(ids),
            "expected_rows": expected[name],
            "ambiguous_name_groups": sum(n > 1 for n in labels.values()),
            "normalized_name_collision_groups": sum(n > 1 for n in slugs.values()),
            "normalized_name_collision_rows": sum(n for n in slugs.values() if n > 1),
        }
        parents = ids
    pairs: dict[str, str] = {}
    bps_ids: set[str] = set()
    pair_count = 0
    for row in read_rows("crosswalk"):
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
    if pair_count != expected["crosswalk"]:
        issues["crosswalk.row_count"] += 1
    # A same-literal join is safe only when identifiers actually correspond.
    # The collision count excludes BPS codes absent from the Kemendagri set.
    changed = sum(kem != bps for kem, bps in pairs.items())
    collisions = sum(kem != bps and bps in mapped_expected for kem, bps in pairs.items())
    return {"valid": not issues, "levels": levels,
            "total_regions": sum(v["rows"] for v in levels.values()),
            "crosswalk": {"rows": pair_count, "unique_kemendagri": len(pairs),
                          "unique_bps": len(bps_ids), "expected_mappings": len(mapped_expected),
                          "missing_mappings": missing, "supported_levels": ["province", "regency"],
                          "different_codes": changed, "same_literal_wrong_region": collisions},
            "issues": dict(sorted(issues.items()))}


def snapshot_manifest(*, snapshot: str = SNAPSHOT) -> dict[str, Any]:
    """Return a fresh, versioned manifest for the five bundled regional CSVs.

    Expected digests come from reviewed package constants, not from recomputing
    hashes of possibly modified files. Metadata is not official certification.
    """
    _check_snapshot(snapshot)
    records = {}
    for name in _REGIONAL_NAMES:
        info = dataset_info(name, snapshot=snapshot)
        records[name] = {
            "rows": info["rows"],
            "sha256": info["sha256"],
            "vintage": info["vintage"],
            "sources": info["sources"],
            "license_note": info["license_note"],
        }
    return {
        "schema_version": 1,
        "snapshot": snapshot,
        "vintage": ("2025 administrative files; mixed crosswalk sources" if snapshot == HISTORICAL_SNAPSHOT
                    else "2025 administrative files with four reviewed label corrections; mixed crosswalk sources"),
        "datasets": records,
    }


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate field in snapshot manifest")
        value[key] = item
    return value


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _source_url(value: Any) -> bool:
    if not _nonempty_string(value) or any(c.isspace() or ord(c) < 32 for c in value):
        return False
    try:
        url = urlsplit(value)
        sensitive = {
            "key", "apikey", "token", "accesstoken", "refreshtoken", "password",
            "passwd", "secret", "credential", "auth", "authorization",
            "signature", "xamzcredential", "xamzsecuritytoken", "xamzsignature",
        }
        query_names = {
            re.sub(r"[^a-z0-9]", "", name.casefold()) for name, _ in parse_qsl(url.query)
        }
        return (url.scheme == "https" and bool(url.hostname)
                and url.username is None and url.password is None
                and not query_names & sensitive)
    except ValueError:
        return False


class _SnapshotSizeError(ValueError):
    """A local input exceeds the configured byte budget."""


def _read_bounded(path: Path, limit: int) -> bytes:
    # Check the visible path and opened file; never read a named pipe/device
    # or filesystem symlink as an ordinary snapshot input. Limit the actual
    # read as well, including if a regular file grows concurrently.
    if path.is_symlink() or not path.is_file():
        raise OSError("Snapshot inputs must be regular local files, not symlinks")
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise OSError("Snapshot input is not a regular file")
        if info.st_size > limit:
            raise _SnapshotSizeError("Snapshot input exceeds byte budget")
        payload = stream.read(limit + 1)
    if len(payload) > limit:
        raise _SnapshotSizeError("Snapshot input exceeds byte budget")
    return payload


def _read_manifest(directory: Path) -> dict[str, Any]:
    try:
        payload = _read_bounded(directory / "manifest.json", _MAX_MANIFEST_BYTES)
        manifest = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object)
    except _SnapshotSizeError as exc:
        raise ValueError("Snapshot manifest exceeds the 1 MiB byte limit") from exc
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError("Cannot read a unique valid manifest.json") from exc
    if not isinstance(manifest, dict) or set(manifest) != {
        "schema_version", "snapshot", "vintage", "datasets"
    }:
        raise ValueError("Invalid snapshot manifest fields")
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ValueError("Expected snapshot manifest schema_version 1")
    if (not isinstance(manifest["snapshot"], str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", manifest["snapshot"])
            or not _nonempty_string(manifest["vintage"])):
        raise ValueError("Invalid snapshot identifier or vintage")
    entries = manifest["datasets"]
    if not isinstance(entries, dict) or set(entries) != set(_REGIONAL_NAMES):
        raise ValueError("Manifest requires exactly five regional datasets")
    for name, entry in entries.items():
        if not isinstance(entry, dict) or set(entry) != {
            "rows", "sha256", "vintage", "sources", "license_note"
        }:
            raise ValueError(f"Invalid metadata fields for {name}")
        if (type(entry["rows"]) is not int or entry["rows"] < 1
                or not isinstance(entry["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
                or not _nonempty_string(entry["vintage"])
                or not _nonempty_string(entry["license_note"])
                or not isinstance(entry["sources"], list)
                or not entry["sources"]
                or not all(_source_url(source) for source in entry["sources"])):
            raise ValueError(f"Invalid metadata for {name}")
    return manifest


def _load_snapshot(
    directory: str | Path,
) -> tuple[dict[str, Any], dict[str, list[dict[str, str]]]]:
    """Read each fixed file once; audit the exact bytes that were hashed."""
    folder = Path(directory)
    manifest = _read_manifest(folder)
    entries = manifest["datasets"]
    issues: Counter[str] = Counter()
    tables: dict[str, list[dict[str, str]]] = {}
    remaining = _MAX_SNAPSHOT_CSV_BYTES
    for name in _REGIONAL_NAMES:
        tables[name] = []
        try:
            payload = _read_bounded(
                folder / (name + ".csv"), min(_MAX_CSV_BYTES, remaining)
            )
            remaining -= len(payload)
        except _SnapshotSizeError:
            issues[f"{name}.too_large"] += 1
            continue
        except OSError:
            issues[f"{name}.unreadable"] += 1
            continue
        if sha256(payload).hexdigest() != entries[name]["sha256"]:
            issues[f"{name}.checksum"] += 1
        try:
            text = payload.decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
            header = reader.fieldnames
            expected_fields = _FIELDS[name]
            if (header is None or len(header) != len(expected_fields)
                    or set(header) != set(expected_fields)):
                issues[f"{name}.header"] += 1
                continue
            for record in reader:
                if None in record or any(value is None for value in record.values()):
                    issues[f"{name}.invalid_row_shape"] += 1
                    continue
                tables[name].append(record)
        except (UnicodeError, csv.Error):
            issues[f"{name}.malformed_csv"] += 1
    expected = {name: entry["rows"] for name, entry in entries.items()}
    report = _audit_rows(tables.__getitem__, expected, issues)
    return ({
        "snapshot": manifest["snapshot"],
        "vintage": manifest["vintage"],
        "manifest": manifest,
        **report,
        "limitations": _limitations() + [
            "Manifest sources and dates are caller assertions; no remote source is retrieved."
        ],
    }, tables)


def validate_snapshot(directory: str | Path) -> dict[str, Any]:
    """Validate a local manifest.json and five regional CSVs without networking.

    Malformed manifests raise ValueError; file/structural errors produce a
    report with valid=False. No bundled or caller files are written or changed.
    """
    report, _ = _load_snapshot(directory)
    return report


def _parent_value(dataset: str, row: Mapping[str, str]) -> str | None:
    parent = _PARENT_COL[dataset]
    return row[parent] if parent else None


def diff_snapshots(
    old_directory: str | Path,
    new_directory: str | Path,
    *,
    transitions: Iterable[Mapping[str, str]] = (),
) -> dict[str, Any]:
    """Compare two validated local snapshots by code, never by a name guess.

    Optional transitions explicitly link removed and added codes of one level
    with caller-provided evidence URLs. Only one-to-one links are accepted;
    split/merge narratives require separate reviewed evidence. Links do not
    suppress the underlying additions/removals, and are not verified facts.
    """
    if (isinstance(transitions, (str, bytes, Mapping))
            or not isinstance(transitions, Iterable)):
        raise ValueError("Expected an iterable of transition mappings")
    old_report, old_tables = _load_snapshot(old_directory)
    new_report, new_tables = _load_snapshot(new_directory)
    if not old_report["valid"] or not new_report["valid"]:
        raise ValueError("Both snapshots must pass validation before comparison")
    old_manifest, new_manifest = old_report["manifest"], new_report["manifest"]
    if (old_manifest["snapshot"] == new_manifest["snapshot"]
            and old_manifest != new_manifest):
        raise ValueError("Snapshot identifier cannot be reused for changed manifest")
    changes: dict[str, Any] = {}
    old_index, new_index = {}, {}
    for name, _, _, _ in _LEVELS:
        old = {row["id"]: row for row in old_tables[name]}
        new = {row["id"]: row for row in new_tables[name]}
        old_index[name], new_index[name] = old, new
        removed = sorted(old.keys() - new.keys())
        added = sorted(new.keys() - old.keys())
        renamed = [
            {"id": code, "before": old[code]["name"], "after": new[code]["name"]}
            for code in sorted(old.keys() & new.keys())
            if old[code]["name"] != new[code]["name"]
        ]
        # Valid hierarchical codes encode their parent prefix. A true
        # reparenting thus changes the code; it needs an explicit transition.
        changes[name] = {
            "added": [new[code] for code in added],
            "removed": [old[code] for code in removed],
            "renamed": renamed,
        }
    old_pairs = {row["kemendagri"]: row["bps"] for row in old_tables["crosswalk"]}
    new_pairs = {row["kemendagri"]: row["bps"] for row in new_tables["crosswalk"]}
    mapping_changes = {
        "added": [{"kemendagri": code, "bps": new_pairs[code]}
                  for code in sorted(new_pairs.keys() - old_pairs.keys())],
        "removed": [{"kemendagri": code, "bps": old_pairs[code]}
                    for code in sorted(old_pairs.keys() - new_pairs.keys())],
        "changed": [{"kemendagri": code, "before": old_pairs[code], "after": new_pairs[code]}
                    for code in sorted(old_pairs.keys() & new_pairs.keys())
                    if old_pairs[code] != new_pairs[code]],
    }
    links = []
    seen_old: set[tuple[str, str]] = set()
    seen_new: set[tuple[str, str]] = set()
    for link in transitions:
        if not isinstance(link, Mapping) or set(link) != {"dataset", "old_id", "new_id", "source"}:
            raise ValueError("Expected transition dataset, old_id, new_id and source")
        dataset, before, after, source = (
            link["dataset"], link["old_id"], link["new_id"], link["source"]
        )
        if (not all(isinstance(v, str) for v in (dataset, before, after))
                or dataset not in old_index or not _source_url(source)):
            raise ValueError("Invalid transition fields")
        old, new = old_index[dataset], new_index[dataset]
        if before not in old or before in new or after not in new or after in old:
            raise ValueError("Transition must link a removed code to an added code of the same level")
        old_key, new_key = (dataset, before), (dataset, after)
        if old_key in seen_old or new_key in seen_new:
            raise ValueError("Transitions must be one-to-one")
        seen_old.add(old_key)
        seen_new.add(new_key)
        links.append({
            "dataset": dataset, "old_id": before, "new_id": after, "source": source,
            "old_name": old[before]["name"], "new_name": new[after]["name"],
            "old_parent": _parent_value(dataset, old[before]),
            "new_parent": _parent_value(dataset, new[after]),
            "reparented": _parent_value(dataset, old[before]) != _parent_value(dataset, new[after]),
            "verified": False,
        })
    return {
        "old_snapshot": old_manifest["snapshot"],
        "new_snapshot": new_manifest["snapshot"],
        "old_vintage": old_manifest["vintage"],
        "new_vintage": new_manifest["vintage"],
        "file_changes": [
            name for name in _REGIONAL_NAMES
            if old_manifest["datasets"][name] != new_manifest["datasets"][name]
        ],
        "levels": changes,
        "crosswalk": mapping_changes,
        "explicit_transitions": sorted(links, key=lambda item: (item["dataset"], item["old_id"])),
        "limitations": _limitations() + [
            "Added and removed codes are not inferred to be renames, splits or mergers.",
            "Explicit transitions and source evidence are assertions supplied by the caller.",
            "Source dates and official currency are not authenticated by local validation.",
        ],
    }
