"""Independently reviewed official label corrections, history and aliases."""

import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from indodatakit import datasets, reference, region


CORRECTIONS = [
    ("1107142046", "Mesjid Gogos", "Mesjid Gogo", "120"),
    ("6211022005", "Papuyu I Sei Pasaman", "Papuyu I Sei. Pasanan", "2645"),
    ("7326031004", "Nanggala Sanpiak Satu", "Nanggala Sanpiak Salu", "3156"),
    ("9504442005", "Leragawi/Megagirakusk", "Leragawi/Megagirakuk", "3796"),
]


class ReviewedSnapshotTests(unittest.TestCase):
    def test_ledger_and_metadata(self):
        self.assertEqual(
            [tuple(row.values()) for row in datasets.village_label_corrections()],
            CORRECTIONS,
        )
        info = reference.dataset_info("villages")
        self.assertEqual(info["corrected_labels"], 4)
        self.assertEqual(info["derived_from"], reference.HISTORICAL_SNAPSHOT)
        self.assertEqual(info["corrections_sha256"], datasets.CORRECTIONS_SHA256)
        self.assertEqual(reference.dataset_info("village_label_corrections")["rows"], 4)
        data = {row["id"]: row["name"] for row in datasets.rows("villages")}
        self.assertEqual(len(data), 83762)
        for code, _, new, _ in CORRECTIONS:
            self.assertEqual(data[code], new)
        audit = reference.audit_regions()
        self.assertTrue(audit["valid"])
        self.assertTrue(audit["village_label_corrections"]["historical_reconstruction_verified"])

    def test_normalized_aliases_and_parent(self):
        for code, old, new, _ in CORRECTIONS:
            with self.subTest(code=code):
                record = region.by_code(code, system="kemendagri")
                parent = region.by_code(code[:6], system="kemendagri")
                ancestor = region.by_code(code[:2], system="kemendagri")
                wrong = region.by_code("32", system="kemendagri")
                self.assertEqual(record.name, new)
                self.assertEqual(region.resolve(old, level="village", parent=parent), record)
                self.assertEqual(region.resolve(new, level="village", parent=parent), record)
                self.assertEqual(region.resolve("  " + old.upper() + " ", level="village", parent=ancestor), record)
                self.assertEqual(region.search(old, level="village", parent=wrong), [])
                prefix = re.split(r"[ /]", old)[0]
                self.assertEqual(region.search(prefix, level="village", partial=True, parent=parent).count(record), 1)

    def test_alias_collision_is_not_silently_resolved(self):
        original = region.by_code(CORRECTIONS[0][0], system="kemendagri")
        other = region.Region(CORRECTIONS[0][1], "village", "1107142999", None, "110714")
        region._names.cache_clear()
        try:
            with patch.object(region, "_index", return_value={original.kemendagri: original, other.kemendagri: other}), patch.object(
                region, "_historical_village_aliases", return_value={original.kemendagri: CORRECTIONS[0][1]}
            ):
                with self.assertRaises(region.AmbiguousRegionError) as error:
                    region.resolve(CORRECTIONS[0][1], level="village")
                self.assertEqual(set(error.exception.candidates), {original, other})
        finally:
            region._names.cache_clear()

    def test_restore_and_diff_historical_snapshot(self):
        old_manifest = reference.snapshot_manifest(snapshot=reference.HISTORICAL_SNAPSHOT)
        raw_manifest = json.dumps(old_manifest, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        # Digest recorded from unmodified public v0.2.0b3 source.
        self.assertEqual(hashlib.sha256(raw_manifest).hexdigest(), "40d1cedc3d3406e03fe0846d97e7c40258ab2db2fb0f3efa0aa9264b282898be")
        with tempfile.TemporaryDirectory() as directory:
            old, new = Path(directory) / "old", Path(directory) / "new"
            for folder, snapshot in ((old, reference.HISTORICAL_SNAPSHOT), (new, reference.SNAPSHOT)):
                folder.mkdir()
                manifest = reference.snapshot_manifest(snapshot=snapshot)
                for name, metadata in manifest["datasets"].items():
                    data = reference.snapshot_csv_bytes(name, snapshot=snapshot)
                    self.assertEqual(hashlib.sha256(data).hexdigest(), metadata["sha256"])
                    (folder / (name + ".csv")).write_bytes(data)
                (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            diff = reference.diff_snapshots(old, new)
            for name, changes in diff["levels"].items():
                self.assertEqual(changes["removed"], [])
                self.assertEqual(changes["added"], [])
                expected = [{"id": code, "before": before, "after": after} for code, before, after, _ in CORRECTIONS] if name == "villages" else []
                self.assertEqual(changes["renamed"], expected)
            self.assertTrue(all(not changes for changes in diff["crosswalk"].values()))

    def test_corrections_fail_closed(self):
        original = reference.snapshot_csv_bytes("villages")
        ledger = datasets._read_correction_bytes()
        with patch.object(datasets, "_read_correction_bytes", return_value=ledger + b"\n"):
            with self.assertRaisesRegex(ValueError, "checksum"):
                datasets.village_label_corrections()
        with self.assertRaisesRegex(ValueError, "checksum"):
            datasets._restore_r1_villages(original + b"\n", ledger)

    def test_official_bps_header_digest(self):
        # Independently extracted from BPS 135/2026 PDF; explicit differences
        # are reference-side naming variants, not changes to administrative names.
        variants = {"31": "DKI JAKARTA", "34": "DI YOGYAKARTA", "7108": "KEPULAUAN SIAU TAGULANDANG BIARO"}
        def normal(value):
            value = re.sub(r"^(kota administrasi|kabupaten administrasi|kabupaten|kota)\s+", "", value, flags=re.I)
            return re.sub(r"[^a-z0-9]", "", value.casefold())

        records = {r["bps"]: normal(variants.get(r["bps"], region.by_code(r["kemendagri"], system="kemendagri").name)) for r in datasets.rows("crosswalk")}
        self.assertEqual(len(records), 552)
        raw = "".join(f"{code}:{name}\n" for code, name in sorted(records.items())).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "bdd7dde98837906daceb4333dd059e07326178d9157f6855b7b636945300d136")
