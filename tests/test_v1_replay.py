"""Research artifact integrity tests; no network or user records."""
import copy
import hashlib
import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from indodatakit import research, __version__
from indodatakit.cli import main


class ReplayTests(unittest.TestCase):
    def setUp(self):
        f = TemporaryDirectory()
        self.addCleanup(f.cleanup)
        self.directory = Path(f.name)
        self.source = self.directory / "source.csv"
        self.source.write_text("x,y,g,private\n1,2,A,SENSITIVE\n3,4,A,SENSITIVE\n5,3,B,SENSITIVE\n6,7,B,SENSITIVE\n",
                               encoding="utf-8")
        self.p = research.prepare_csv(self.source, method="ttest.welch", columns=["x"],
                                      input_number_format="machine", group_column="g", group_labels=["A", "B"])
        self.bundle = self.directory / "bundle.json"
        self.bundle.write_text(json.dumps({"request": self.p.request, "manifest": self.p.manifest}), encoding="utf-8")

    def test_roundtrip_and_prior_releases(self):
        report = research.verify_bundle(self.source, self.bundle)
        self.assertEqual(report, {"valid": True, "schema_version": "1.0",
                                  "prepared_with": __version__, "verified_with": __version__,
                                  "rows_read": 4, "rows_included": 4, "rows_omitted": 0})
        for version in ("0.3.0b1", "1.0.0rc1", "1.0.0", "1.0.1"):
            with self.subTest(version=version):
                older = dict(self.p.manifest, indodatakit_version=version, statcore_tested_version="1.1.2")
                self.assertEqual(research.verify_csv(self.source, self.p.request, older)["prepared_with"], version)
                with self.assertRaisesRegex(ValueError, "verification failed"):
                    research.verify_csv(self.source, self.p.request,
                                        dict(older, statcore_tested_version="1.2.0"))
        self.assertEqual(self.p.manifest["statcore_tested_version"], "1.2.0")
        self.assertNotIn("SENSITIVE", json.dumps(report))

    def test_actual_prior_published_release_bundles(self):
        # Generated with the separately installed public PyPI versions,
        # not synthesized by editing a current manifest.
        fixtures = Path(__file__).resolve().parent / "fixtures" / "research"
        for version in ("1.0.0", "1.0.1"):
            with self.subTest(version=version):
                bundle = fixtures / f"bundle-{version}.json"
                self.assertEqual(research.verify_bundle(fixtures / "source.csv", bundle)["prepared_with"], version)
                original = json.loads(bundle.read_text(encoding="utf-8"))
                self.assertEqual(original["manifest"]["statcore_tested_version"], "1.1.2")

    def test_all_methods(self):
        for method in research.METHODS:
            with self.subTest(method=method):
                kwargs = {"group_column": "g", "group_labels": ["A", "B"]} if method == "ttest.welch" else {}
                p = research.prepare_csv(self.source, method=method,
                                         columns=["x", "y"] if method in ("ttest.paired", "pearson", "spearman") else ["x"],
                                         input_number_format="machine", **kwargs)
                self.assertTrue(research.verify_csv(self.source, p.request, p.manifest)["valid"])

    def test_changed_request_even_with_rehashed_manifest(self):
        request = copy.deepcopy(self.p.request)
        request["params"]["group_a"][0] = 99.0
        manifest = dict(self.p.manifest)
        manifest["request_sha256"] = hashlib.sha256(json.dumps(request, sort_keys=True, separators=(",", ":"),
                                                               ensure_ascii=False).encode()).hexdigest()
        with self.assertRaisesRegex(ValueError, "verification failed"):
            research.verify_csv(self.source, request, manifest)

    def test_changed_unselected_source_byte(self):
        self.source.write_bytes(self.source.read_bytes().replace(b"SENSITIVE", b"CHANGED"))
        with self.assertRaisesRegex(ValueError, "verification failed"):
            research.verify_bundle(self.source, self.bundle)

    def test_invalid_manifests(self):
        for value in ({"rows_read": 99}, {"schema_version": "9"}, {"indodatakit_version": "unknown"},
                      {"statcore_tested_version": "9"}, {"columns": [{"name": [], "rule": "number"}]},
                      {"options": {"nan_policy": "omit"}}, {"extra": True}, {"group_labels": ["B", "A"]},
                      {"max_rows": True}, {"columns": None}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "verification failed"):
                research.verify_csv(self.source, self.p.request, dict(self.p.manifest, **value))

    def test_malformed_json_and_bounds(self):
        for content in ('{"request": {}, "request": {}, "manifest": {}}', '{"request": NaN}', '[]', '1e999',
                        '{"request": {"secret": Infinity}, "manifest": {}}'):
            self.bundle.write_text(content, encoding="utf-8")
            with self.subTest(content=content), self.assertRaises(ValueError):
                research.verify_bundle(self.source, self.bundle)
        self.bundle.write_bytes(b'{"request":"\xff"}')
        with self.assertRaises(ValueError):
            research.verify_bundle(self.source, self.bundle)
        with patch.object(research, "MAX_SOURCE_BYTES", 5), self.assertRaisesRegex(ValueError, "8 MiB"):
            research.verify_bundle(self.source, self.bundle)

    def test_cli_bundle_pair_and_errors(self):
        request, manifest = self.directory / "r.json", self.directory / "m.json"
        request.write_text(self.p.request_json(), encoding="utf-8")
        manifest.write_text(self.p.manifest_json(), encoding="utf-8")
        base = ["research-verify", str(self.source)]
        for opts in (["--bundle", str(self.bundle)], ["--request", str(request), "--manifest", str(manifest)]):
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(base + opts), 0)
                self.assertTrue(json.loads(out.getvalue())["valid"])
        for opts in (["--bundle", str(self.bundle), "--manifest", str(manifest)], ["--request", str(request)]):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                self.assertEqual(main(base + opts), 2)
                self.assertEqual(out.getvalue(), "")
        request.write_text('{"request":"SENSITIVE"}', encoding="utf-8")
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as error:
            self.assertEqual(main(base + ["--request", str(request), "--manifest", str(manifest)]), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("SENSITIVE", error.getvalue())
