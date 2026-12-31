"""Independently checked evidence and fail-closed snapshot comparisons."""

from __future__ import annotations

import csv
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from indodatakit import datasets, reference, region


_FIELDS = {
    "provinces": ("id", "name"),
    "regencies": ("id", "province_id", "name"),
    "districts": ("id", "regency_id", "name"),
    "villages": ("id", "district_id", "name"),
    "crosswalk": ("kemendagri", "bps"),
}
_SYNTHETIC = {
    "provinces": [("11", "Province A"), ("12", "Province B")],
    "regencies": [("1101", "11", "Kabupaten A"), ("1102", "11", "Kabupaten B"), ("1201", "12", "Kabupaten C")],
    "districts": [("110101", "1101", "District A"), ("120101", "1201", "District B")],
    "villages": [("1101012001", "110101", "Village A"), ("1201012001", "120101", "Village B")],
    "crosswalk": [("11", "11"), ("12", "12"), ("1101", "1101"), ("1102", "1102"), ("1201", "1201")],
}


def write_snapshot(folder: Path, snapshot: str, tables=None):
    folder.mkdir()
    entries = {}
    if tables is None:
        tables = _SYNTHETIC
    for name, records in tables.items():
        path = folder / (name + ".csv")
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(_FIELDS[name])
            writer.writerows(records)
        entries[name] = {
            "rows": len(records),
            "sha256": sha256(path.read_bytes()).hexdigest(),
            "vintage": "synthetic test only",
            "sources": ["https://example.invalid/synthetic"],
            "license_note": "Synthetic fixtures only",
        }
    m = {
        "schema_version": 1,
        "snapshot": snapshot,
        "vintage": "synthetic test only",
        "datasets": entries,
    }
    (folder / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    return m


class SnapshotEvidenceTests(unittest.TestCase):
    def test_bundled_manifest_and_collision_metrics(self):
        m = reference.snapshot_manifest()
        self.assertEqual(m["schema_version"], 1)
        self.assertEqual(m["snapshot"], reference.SNAPSHOT)
        self.assertEqual(set(m["datasets"]), set(_FIELDS))
        m["datasets"]["provinces"]["sources"].clear()
        self.assertTrue(reference.snapshot_manifest()["datasets"]["provinces"]["sources"])
        with TemporaryDirectory() as td:
            folder = Path(td)
            data = files("indodatakit").joinpath("data")
            for name in _FIELDS:
                (folder / f"{name}.csv").write_bytes(data.joinpath(f"{name}.csv").read_bytes())
            (folder / "manifest.json").write_text(json.dumps(reference.snapshot_manifest()), encoding="utf-8")
            external = reference.validate_snapshot(folder)
            internal = reference.audit_regions()
            self.assertTrue(external["valid"], external["issues"])
            self.assertEqual(external["levels"], internal["levels"])
            self.assertEqual(external["crosswalk"], internal["crosswalk"])
            self.assertEqual(internal["total_regions"], 91599)
            self.assertEqual(internal["levels"]["villages"]["ambiguous_name_groups"], 16)
            self.assertEqual(internal["levels"]["villages"]["normalized_name_collision_groups"], 17)
            self.assertEqual(internal["levels"]["villages"]["normalized_name_collision_rows"], 34)
            self.assertEqual(internal["crosswalk"]["different_codes"], 205)
            self.assertEqual(internal["crosswalk"]["same_literal_wrong_region"], 174)

    def test_all_provinces_against_independent_sirusa_classification(self):
        # Official SIRUSA variable ID 225782 (Survei Angkatan Kerja Nasional
        # February 2024; metadata updated 27 August 2026), checked 31 Dec 2026.
        # https://sirusa.bps.go.id/metadata/variabel/b3cc6636-8cf9-9c1c-6be4-d37e22fc02f0
        # These fixed expected labels are a regression fixture, not a live API.
        expected = {
            "11": "Aceh", "12": "Sumatera Utara", "13": "Sumatera Barat", "14": "Riau",
            "15": "Jambi", "16": "Sumatera Selatan", "17": "Bengkulu", "18": "Lampung",
            "19": "Kepulauan Bangka Belitung", "21": "Kepulauan Riau", "31": "DKI Jakarta",
            "32": "Jawa Barat", "33": "Jawa Tengah", "34": "DI Yogyakarta", "35": "Jawa Timur",
            "36": "Banten", "51": "Bali", "52": "Nusa Tenggara Barat", "53": "Nusa Tenggara Timur",
            "61": "Kalimantan Barat", "62": "Kalimantan Tengah", "63": "Kalimantan Selatan",
            "64": "Kalimantan Timur", "65": "Kalimantan Utara", "71": "Sulawesi Utara",
            "72": "Sulawesi Tengah", "73": "Sulawesi Selatan", "74": "Sulawesi Tenggara",
            "75": "Gorontalo", "76": "Sulawesi Barat", "81": "Maluku", "82": "Maluku Utara",
            "91": "Papua Barat", "92": "Papua Barat Daya", "94": "Papua", "95": "Papua Selatan",
            "96": "Papua Tengah", "97": "Papua Pegunungan",
        }
        self.assertEqual({r.bps for r in region.children()}, set(expected))
        for code, name in expected.items():
            with self.subTest(code=code):
                self.assertEqual(region.by_code(code, system="bps"), region.resolve(name, level="province"))

    def test_all_regencies_against_reconciled_historical_bps_digest(self):
        # Independently transcribed official BPS SIRUSA 217430 classification:
        # 484 normalized matches, four spelling variants, 26 legacy Papua
        # codes. The replacement code labels were checked against BPS
        # IKK Lingga 2023 national tables pp.66-67. See docs/dataset-provenance.md
        # for sources, exception mapping and deterministic digest construction.
        # This verifies historical BPS-side labels, not official current-year
        # Kemendagri names or an authoritative crosswalk.
        def normalized(name):
            label = re.sub(
                r"^(?:kota administrasi|kabupaten administrasi|kabupaten|kota)\s+",
                "", name.lower(),
            )
            return re.sub(r"[^a-z0-9]+", "", label)

        records = [
            f"{r.code('bps')}:{normalized(r.name)}"
            for p in region.children() for r in region.children(p)
        ]
        self.assertEqual(len(records), 514)
        self.assertEqual(len({row.split(":")[0] for row in records}), 514)
        digest = sha256(("\n".join(sorted(records)) + "\n").encode("utf-8")).hexdigest()
        self.assertEqual(digest, "7ac194340edf57483b86eb11b66dfc14a5761dfc4eff5bb52713ca57fa6d3e1a")

    def test_all_region_search_roundtrips_include_right_candidate(self):
        counts = [0, 0]
        for level, dataset, parent_key in (
            ("province", "provinces", None), ("regency", "regencies", "province_id"),
            ("district", "districts", "regency_id"), ("village", "villages", "district_id"),
        ):
            for row in datasets.rows(dataset):
                actual = region.by_code(row["id"], system="kemendagri")
                parent = region.by_code(row[parent_key], system="kemendagri") if parent_key else None
                found = region.search(actual.name, level=level, parent=parent)
                self.assertIn(actual, found)
                counts[len(found) > 1] += 1
        self.assertEqual(counts, [91565, 34])
        for row in datasets.rows("crosswalk"):
            actual = region.by_code(row["kemendagri"], system="kemendagri")
            self.assertEqual(actual.bps, row["bps"])
            self.assertEqual(region.by_code(row["bps"], system="bps"), actual)


class SnapshotValidationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.old = self.root / "old"
        self.new = self.root / "new"
        self.manifest = write_snapshot(self.old, "synthetic-old")

    def rewrite_manifest(self):
        (self.old / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def rewrite_file(self, name, raw, *, count=None):
        (self.old / f"{name}.csv").write_bytes(raw)
        self.manifest["datasets"][name]["sha256"] = sha256(raw).hexdigest()
        if count is not None:
            self.manifest["datasets"][name]["rows"] = count
        self.rewrite_manifest()

    def test_verified_fixture_and_same_snapshot_diff(self):
        result = reference.validate_snapshot(self.old)
        self.assertTrue(result["valid"], result["issues"])
        self.assertEqual(result["total_regions"], 9)
        self.assertEqual(result["crosswalk"]["missing_mappings"], 0)
        compare = reference.diff_snapshots(self.old, self.old)
        self.assertEqual(compare["file_changes"], [])
        self.assertEqual(compare["explicit_transitions"], [])
        self.assertTrue(all(not any(data.values()) for data in compare["levels"].values()))
        self.assertFalse(any(compare["crosswalk"].values()))

    def test_corruption_and_wrong_count_are_detected(self):
        p = self.old / "villages.csv"
        p.write_bytes(p.read_bytes() + b"1101012002,110101,New village\n")
        result = reference.validate_snapshot(self.old)
        self.assertFalse(result["valid"])
        self.assertIn("villages.checksum", result["issues"])
        self.assertIn("villages.row_count", result["issues"])
        with self.assertRaisesRegex(ValueError, "Both snapshots"):
            reference.diff_snapshots(self.old, self.old)

    def test_file_errors_and_structure(self):
        self.rewrite_file("villages", b"id,district_id,name\n1101012001,110101,A\n1101012001,120101,B\n")
        result = reference.validate_snapshot(self.old)
        self.assertFalse(result["valid"])
        self.assertIn("villages.duplicate_code", result["issues"])
        self.assertIn("villages.invalid_parent", result["issues"])
        (self.old / "districts.csv").unlink()
        self.assertIn("districts.unreadable", reference.validate_snapshot(self.old)["issues"])

    def test_schema_and_encoding_errors(self):
        for raw, issue in [
            (b"id,id,name\n11,11,A\n", "provinces.header"),
            (b"id,name\n11,A,extra\n", "provinces.invalid_row_shape"),
            (b"id,name\n11\n", "provinces.invalid_row_shape"),
            (b"id,name\n11,\"unclosed\n", "provinces.malformed_csv"),
            (b"id,name\n11,\xff\n", "provinces.malformed_csv"),
        ]:
            with self.subTest(issue=issue):
                self.rewrite_file("provinces", raw)
                self.assertIn(issue, reference.validate_snapshot(self.old)["issues"])

    def test_malformed_manifest_rejected(self):
        path = self.old / "manifest.json"
        path.write_text('{"schema_version": 1, "schema_version": 2}', encoding="utf-8")
        with self.assertRaises(ValueError):
            reference.validate_snapshot(self.old)
        self.manifest["schema_version"] = True
        self.rewrite_manifest()
        with self.assertRaises(ValueError):
            reference.validate_snapshot(self.old)
        self.manifest["schema_version"] = 1
        self.manifest["datasets"]["villages"]["sources"] = ["https://username:password@example.invalid"]
        self.rewrite_manifest()
        with self.assertRaises(ValueError):
            reference.validate_snapshot(self.old)

    def test_credentials_and_secret_query_fields_rejected(self):
        for source in (
            "https://example.invalid/reference?api_key=secret",
            "https://example.invalid/reference?access-token=secret",
            "https://example.invalid/reference?X-Amz-Signature=secret",
            "https://user:password@example.invalid/reference",
        ):
            with self.subTest(source=source):
                self.manifest["datasets"]["villages"]["sources"] = [source]
                self.rewrite_manifest()
                with self.assertRaises(ValueError):
                    reference.validate_snapshot(self.old)

    def test_input_size_limits_checked_before_parse(self):
        with patch("indodatakit.reference._MAX_MANIFEST_BYTES", 10):
            with self.assertRaisesRegex(ValueError, "byte limit"):
                reference.validate_snapshot(self.old)
        with patch("indodatakit.reference._MAX_CSV_BYTES", 10):
            result = reference.validate_snapshot(self.old)
            self.assertIn("provinces.too_large", result["issues"])
            self.assertFalse(result["valid"])
        with patch("indodatakit.reference._MAX_SNAPSHOT_CSV_BYTES", 100):
            result = reference.validate_snapshot(self.old)
            self.assertTrue(any(issue.endswith(".too_large") for issue in result["issues"]))

    def test_bad_transition_container_rejected(self):
        self.modified()
        for transitions in (None, "invalid", b"invalid", {"dataset": "villages"}, 42):
            with self.subTest(transitions=transitions), self.assertRaisesRegex(ValueError, "iterable"):
                reference.diff_snapshots(self.old, self.new, transitions=transitions)

    def test_mapping_validation_rejects_inconsistent_parent_and_duplicate(self):
        self.rewrite_file("crosswalk", b"kemendagri,bps\n11,11\n12,12\n1101,1201\n1102,1102\n1201,1201\n")
        result = reference.validate_snapshot(self.old)
        self.assertIn("crosswalk.parent_mismatch", result["issues"])
        self.assertIn("crosswalk.duplicate_pair", result["issues"])

    def modified(self, snapshot="synthetic-new"):
        new = {k: list(v) for k, v in _SYNTHETIC.items()}
        new["provinces"][0] = ("11", "Province A renamed")
        new["villages"][0] = ("1201012002", "120101", "Village A")
        new["crosswalk"][2] = ("1101", "1102")
        new["crosswalk"][3] = ("1102", "1101")
        write_snapshot(self.new, snapshot, new)

    def test_comparison_renames_and_explicit_reparent(self):
        self.modified()
        no_inference = reference.diff_snapshots(self.old, self.new)
        self.assertEqual(no_inference["levels"]["provinces"]["renamed"], [
            {"id": "11", "before": "Province A", "after": "Province A renamed"}
        ])
        self.assertEqual(no_inference["explicit_transitions"], [])
        self.assertEqual(no_inference["levels"]["villages"]["added"][0]["id"], "1201012002")
        self.assertEqual(no_inference["levels"]["villages"]["removed"][0]["id"], "1101012001")
        self.assertEqual(len(no_inference["crosswalk"]["changed"]), 2)
        self.assertEqual(no_inference["file_changes"], ["provinces", "villages", "crosswalk"])
        transition = {
            "dataset": "villages", "old_id": "1101012001", "new_id": "1201012002",
            "source": "https://example.invalid/synthetic",
        }
        diff = reference.diff_snapshots(self.old, self.new, transitions=[transition])
        self.assertTrue(diff["explicit_transitions"][0]["reparented"])
        self.assertFalse(diff["explicit_transitions"][0]["verified"])
        self.assertEqual(diff["explicit_transitions"][0]["old_parent"], "110101")
        self.assertEqual(diff["explicit_transitions"][0]["new_parent"], "120101")
        self.assertEqual(diff["levels"], no_inference["levels"])
        with self.assertRaisesRegex(ValueError, "one-to-one"):
            reference.diff_snapshots(self.old, self.new, transitions=[transition, transition])
        with self.assertRaises(ValueError):
            reference.diff_snapshots(self.old, self.new, transitions=[{**transition, "old_id": "1201012001"}])

    def test_changed_manifest_cannot_reuse_snapshot_id(self):
        self.modified("synthetic-old")
        with self.assertRaisesRegex(ValueError, "identifier"):
            reference.diff_snapshots(self.old, self.new)


if __name__ == "__main__":
    unittest.main()
