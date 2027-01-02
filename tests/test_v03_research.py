from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from indodatakit import research
from indodatakit.cli import main


class ResearchAdapterTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.path = Path(fixture.name) / "private.csv"

    def csv(self, text):
        self.path.write_bytes(text.encode("utf-8"))
        return self.path

    def prepare(self, **kwargs):
        return research.prepare_csv(self.path, method=kwargs.pop("method", "describe"),
                                    columns=kwargs.pop("columns", ["x"]),
                                    input_number_format=kwargs.pop("input_number_format", "machine"), **kwargs)

    def test_machine_and_local_decimal_policy_and_private_fields(self):
        self.csv("\ufeffx;name\r\n1,234;SECRET-USER\r\n2,345;OTHER\r\n")
        result = self.prepare(delimiter=";", input_number_format="indonesian")
        self.assertEqual(result.request, {"method": "describe", "params": {"nan_policy": "raise", "values": [1.234, 2.345]}})
        self.assertEqual(result.manifest["source_sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(result.manifest["request_sha256"], hashlib.sha256(result.request_json().encode()).hexdigest())
        self.assertNotIn("SECRET-USER", result.request_json() + result.manifest_json())
        self.assertNotIn("private.csv", result.manifest_json())
        self.assertNotIn("name", [x["name"] for x in result.manifest["columns"]])
        self.assertEqual(result.manifest_json(), self.prepare(delimiter=";", input_number_format="indonesian").manifest_json())
        with self.assertRaisesRegex(ValueError, "Invalid or unsafe"):
            self.prepare(delimiter=";")
        self.csv("x\n1.234\n")
        self.assertEqual(self.prepare().request["params"]["values"], [1.234])
        self.assertEqual(self.prepare(input_number_format="indonesian").request["params"]["values"], [1234.0])

    def test_indonesian_currency_and_percent_with_paired_omission(self):
        self.csv("x;y\nRp1.250,50;12,5%\n;2%\nRp2.000;20%\nRp3.000;30%\n")
        r = self.prepare(method="pearson", columns=["x", "y"], rules={"x": "currency", "y": "percent"},
                         input_number_format="indonesian", delimiter=";", missing="omit", alpha=0.05)
        self.assertEqual(r.request["params"]["group_a"], [1250.5, 2000, 3000])
        self.assertEqual(r.request["params"]["group_b"], [.125, .2, .3])
        self.assertEqual(r.manifest["rows_omitted"], 1)
        self.assertEqual(r.manifest["rows_included"], 3)
        self.assertEqual(r.manifest["sample_sizes"], {"A": 3, "B": 3})
        self.assertEqual(r.manifest["options"]["alpha"], 0.05)
        with self.assertRaisesRegex(ValueError, "Missing selected"):
            self.prepare(method="pearson", columns=["x", "y"], rules={"x": "currency", "y": "percent"},
                         input_number_format="indonesian", delimiter=";")
        self.csv("x;y\n;not-a-number\n1;2\n3;4\n5;6\n")
        with self.assertRaisesRegex(ValueError, "Invalid or unsafe"):
            self.prepare(method="pearson", columns=["x", "y"], delimiter=";", missing="omit")

    def test_explicit_welch_groups_and_counts(self):
        self.csv("x,g\n2,control\n4,treatment\n6,control\n,control\n8,treatment\n9,\n")
        args = dict(method="ttest.welch", group_column="g", group_labels=["treatment", "control"], missing="omit",
                    alternative="greater")
        r = self.prepare(**args)
        self.assertEqual(r.request["params"], {"nan_policy": "raise", "alternative": "greater", "group_a": [4, 8], "group_b": [2, 6]})
        self.assertEqual(r.manifest["rows_omitted"], 2)
        self.assertEqual(r.manifest["group_labels"], ["treatment", "control"])
        self.csv("x,g\n2,unknown-private-label\n4,control\n")
        with self.assertRaisesRegex(ValueError, "Unexpected group in data row 1") as exc:
            self.prepare(**args)
        self.assertNotIn("unknown-private-label", str(exc.exception))

    def test_method_shapes_and_alpha(self):
        self.csv("x,y\n1,4\n2,2\n4,3\n")
        for m in ("ttest.one", "ci.mean", "describe"):
            with self.subTest(method=m):
                self.assertIn("values", self.prepare(method=m).request["params"])
        for m in ("pearson", "spearman", "ttest.paired"):
            with self.subTest(method=m):
                r = self.prepare(method=m, columns=["x", "y"])
                self.assertEqual(r.request["params"]["group_a"], [1, 2, 4])
                self.assertEqual(r.request["params"]["group_b"], [4, 2, 3])
        self.assertEqual(self.prepare(method="ttest.one", mu=1.5).request["params"]["mu"], 1.5)
        for opts in ({"alpha": .05}, {"alternative": "greater"}, {"mu": 0},
                     {"method": "ci.mean", "alternative": "less"}, {"method": "ttest.one", "alpha": 0},
                     {"method": "ttest.one", "alpha": True}, {"method": "ttest.one", "alpha": 1e-20},
                     {"method": "ttest.one", "mu": math.inf}, {"method": "ttest.one", "mu": True},
                     {"method": "ttest.one", "alternative": "wrong"}):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                self.prepare(**opts)

    def test_configuration_rejected_without_reading(self):
        cases = [dict(method="bad"), dict(columns="x"), dict(columns=["x", "y"]), dict(columns=[""]),
                 dict(method="pearson", columns=["x", "x"]), dict(input_number_format="auto"),
                 dict(missing="coerce"), dict(delimiter="!!"), dict(max_rows=0), dict(max_rows=True),
                 dict(max_rows=25001), dict(rules={"other": "number"}), dict(rules={"x":"text"}),
                 dict(rules={"x": []}), dict(rules=[]), dict(method="ttest.welch"),
                 dict(method="ttest.welch", group_column="x", group_labels=["A", "B"]),
                 dict(method="ttest.welch", group_column="g", group_labels=["A", "A"]),
                 dict(method="ttest.welch", group_column="g", group_labels=["A"]),
                 dict(group_column="g"), dict(group_labels=["A", "B"])]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.prepare(**kwargs)

    def test_invalid_source_shapes_and_limits(self):
        for content in ("", "x,x\n1,2\n", "x,\n1,2\n", "y\n1\n", "x,y\n1\n", 'x\n"unfinished\n'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.csv(content)
                self.prepare()
        self.path.write_bytes(b"x\n\xff\n")
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            self.prepare()
        self.path.write_bytes(b"x\n" + b"1\n" * 10)
        with self.assertRaisesRegex(ValueError, "max_rows"):
            self.prepare(max_rows=2)
        with patch.object(research, "MAX_SOURCE_BYTES", 4), self.assertRaisesRegex(ValueError, "8 MiB"):
            self.prepare()
        self.csv("x\n1\n")
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            self.prepare(method="ci.mean")
        self.csv("x,g\n1,A\n2,A\n3,B\n")
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            self.prepare(method="ttest.welch", group_column="g", group_labels=["A", "B"])

    def test_unsafe_numeric_values_and_request_integrity(self):
        for value in ("9007199254740993", "9007199254740992", "0.123456789012345678", "NaN", "Infinity", "1e99", "0." + "0"*150 + "1", "1" + "0" * 101):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Invalid or unsafe"):
                self.csv("x\n" + value + "\n")
                self.prepare(missing="omit")
        self.csv("x\n9007199254740991\n-0.0\n0.1\n")
        r = self.prepare()
        self.assertEqual(r.request["params"]["values"], [9007199254740991.0, 0.0, 0.1])
        r.request["params"]["values"][0] = 5
        with self.assertRaisesRegex(ValueError, "differs"):
            r.manifest_json()

    def test_cli_request_manifest_bundle_and_errors(self):
        self.csv("x,g\n1,A\n3,A\n2,B\n4,B\n")
        base = ["research", str(self.path), "--method", "ttest.welch", "--columns", "x", "--rules", "number",
                "--input-number-format", "machine", "--group-column", "g", "--group-labels", "A", "B"]
        outputs = {}
        for mode in ("request", "bundle", "manifest"):
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(base + ["--output", mode]), 0)
            outputs[mode] = json.loads(out.getvalue())
        self.assertEqual(outputs["bundle"]["request"], outputs["request"])
        self.assertEqual(outputs["bundle"]["manifest"], outputs["manifest"])
        for opts in (["--rules", "number", "currency"], ["--max-rows", "2"]):
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(base + opts), 2)
            self.assertEqual(output.getvalue(), "")


try:
    from statcore_labs import run_request
    from scipy import stats
except ImportError:
    run_request = None
    stats = None


@unittest.skipIf(run_request is None, "Optional independent integration requires an independently installed tested StatCore release (Python 3.11+)")
class StatCoreIntegrationTests(unittest.TestCase):
    def test_real_statcore_and_scipy_reference(self):
        from importlib.metadata import version
        # Replaying a published manifest must retain its original release baseline.
        self.assertEqual(research.STATCORE_TESTED_VERSIONS, ("1.1.2", "1.2.0"))
        engine = version("statcore-labs")
        self.assertIn(engine, (*research.STATCORE_TESTED_VERSIONS, "1.2.1", "1.2.3"))
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "sample.csv"
            with source.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream, delimiter=";")
                writer.writerow(["x", "y", "group"])
                writer.writerows(zip([1, 2, 3, 4, 5, 6], [2, 4, 1, 3, 5, 7], ["A"]*3+["B"]*3))
            for method in research.METHODS:
                with self.subTest(method=method):
                    paired = method in {"ttest.paired", "pearson", "spearman"}
                    kwargs = {"group_column": "group", "group_labels": ["A", "B"]} if method == "ttest.welch" else {}
                    r = research.prepare_csv(source, method=method, columns=["x", "y"] if paired else ["x"],
                                             input_number_format="machine", delimiter=";", **kwargs)
                    self.assertEqual(r.manifest["statcore_tested_version"], "1.2.0")
                    request = json.loads(r.request_json())
                    manifest = json.loads(r.manifest_json())
                    result = run_request(request)
                    verified = research.verify_csv(source, request, manifest)
                    self.assertTrue(verified["valid"])
                    self.assertEqual(verified["rows_included"], 6)
                    self.assertEqual(manifest["statcore_tested_version"], "1.2.0")
                    if engine != "1.2.0":
                        with self.assertRaises(ValueError):
                            research.verify_csv(source, request, {**manifest, "statcore_tested_version": engine})
                    self.assertEqual(result["status"], "ok", result)
                    self.assertEqual(result["provenance"]["sdk"], engine)
                    if method == "describe":
                        self.assertAlmostEqual(result["details"]["mean"], 3.5)
                    elif method == "ci.mean":
                        self.assertAlmostEqual(result["estimate"]["value"], 3.5)
                        bounds = stats.t.interval(0.95, df=5, loc=3.5, scale=stats.sem([1, 2, 3, 4, 5, 6]))
                        interval = result["confidenceInterval"]
                        self.assertAlmostEqual(interval["level"], 0.95)
                        self.assertAlmostEqual(interval["low"], bounds[0], places=10)
                        self.assertAlmostEqual(interval["high"], bounds[1], places=10)
                    elif method == "ttest.one":
                        self.assertAlmostEqual(result["pValue"], stats.ttest_1samp([1,2,3,4,5,6], 0).pvalue)
                    elif method == "ttest.welch":
                        self.assertAlmostEqual(result["pValue"], stats.ttest_ind([1,2,3], [4,5,6], equal_var=False).pvalue)
                    elif method == "ttest.paired":
                        self.assertAlmostEqual(result["pValue"], stats.ttest_rel([1,2,3,4,5,6], [2,4,1,3,5,7]).pvalue)
                    elif method == "pearson":
                        self.assertAlmostEqual(result["statistic"], stats.pearsonr([1,2,3,4,5,6], [2,4,1,3,5,7]).statistic)
                    elif method == "spearman":
                        self.assertAlmostEqual(result["statistic"], stats.spearmanr([1,2,3,4,5,6], [2,4,1,3,5,7]).statistic)
