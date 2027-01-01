"""Exercise the new commands end-to-end on local, synthetic inputs."""

import csv
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from indodatakit import bps, geo
from indodatakit.cli import main


class HardeningCLI(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_machine_round_trip_and_budget(self):
        with TemporaryDirectory() as tmp:
            source, cleaned, again, schema = [Path(tmp) / n for n in
                ("source.csv", "cleaned.csv", "again.csv", "schema.json")]
            source.write_text("id;amount;email\n001;1,234;demo@example.invalid\n", encoding="utf-8")
            schema.write_text('{"amount":"number","email":"redact"}', encoding="utf-8")
            code, out, _ = self.run_cli("csv", str(source), str(cleaned), "--schema", str(schema),
                "--delimiter", ";", "--columns", "id", "amount")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["columns"]["email"]["valid"], 1)
            with cleaned.open(encoding="utf-8", newline="") as f:
                self.assertEqual(list(csv.reader(f, delimiter=";")), [["id", "amount"], ["001", "1.234"]])
            schema.write_text('{"amount":"number"}', encoding="utf-8")
            code, _, _ = self.run_cli("csv", str(cleaned), str(again), "--schema", str(schema),
                "--delimiter", ";", "--input-number-format", "machine", "--max-invalid", "0")
            self.assertEqual(code, 0)
            self.assertEqual(again.read_bytes(), cleaned.read_bytes())
            source.write_text("id;amount\n001;bad\n", encoding="utf-8")
            old = again.read_bytes()
            code, out, _ = self.run_cli("csv", str(source), str(again), "--schema", str(schema),
                "--delimiter", ";", "--errors", "coerce", "--max-invalid", "0", "--overwrite")
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["invalid"], 1)
            self.assertEqual(again.read_bytes(), old)

    def test_snapshot_and_diff_commands(self):
        rc, out, _ = self.run_cli("snapshot-manifest")
        self.assertEqual(rc, 0)
        self.assertIsInstance(json.loads(out), dict)
        with patch("indodatakit.cli.reference.validate_snapshot", return_value={"valid": False}):
            self.assertEqual(self.run_cli("validate-snapshot", "fixture")[0], 1)
        with patch("indodatakit.cli.reference.diff_snapshots", return_value={"same": True}) as mock:
            rc, out, _ = self.run_cli("diff-snapshots", "old", "new")
            self.assertEqual((rc, json.loads(out)), (0, {"same": True}))
            mock.assert_called_once_with("old", "new", transitions=())

    def test_bps_all_pages_and_no_partial_output(self):
        with patch("indodatakit.cli.bps.BPSClient") as client:
            client.return_value.iter_domains.return_value = iter([{"domain_id": "0000"}])
            rc, out, err = self.run_cli("bps", "domains", "--all-pages", "--kind", "all",
                                        "--max-pages", "3", "--max-items", "5")
            self.assertEqual((rc, json.loads(out), err.strip()), (0, [{"domain_id": "0000"}], bps.ATTRIBUTION))
            client.return_value.iter_domains.assert_called_once_with("all", max_pages=3, max_items=5)

            def broken():
                yield {"domain_id": "0000"}
                raise bps.BPSError("Catalog incomplete")

            client.return_value.iter_domains.return_value = broken()
            rc, out, _ = self.run_cli("bps", "domains", "--all-pages")
            self.assertEqual((rc, out), (2, ""))
            client.reset_mock()
            self.assertEqual(self.run_cli("bps", "data", "--all-pages")[0], 2)
            client.assert_not_called()

    def test_bps_request_budget_cli(self):
        with patch("indodatakit.cli.bps.BPSClient") as client:
            client.return_value.variables.return_value = {"status": "OK"}
            rc, out, err = self.run_cli("bps", "variables", "--request-budget", "2.5")
            self.assertEqual((rc, json.loads(out), err.strip()), (0, {"status": "OK"}, bps.ATTRIBUTION))
            self.assertEqual(client.call_args.kwargs["request_budget"], 2.5)

    def test_bps_provenance_decimal_cli(self):
        payload = {
            "var": [{"val": 2, "label": "Variable"}],
            "vervar": [{"val": 1, "label": "Region"}],
            "turvar": [{"val": 3, "label": "Category"}],
            "tahun": [{"val": 4, "label": "Period"}],
            "turtahun": [{"val": 5, "label": "Subperiod"}],
            "datacontent": {"12345": Decimal("9007199254740993.0")},
        }
        with patch("indodatakit.cli.bps.BPSClient") as client:
            client.return_value.data_with_metadata.return_value = {"payload": payload, "provenance": {"provider": "BPS"}}
            rc, out, _ = self.run_cli("bps", "data", "--variable", "2", "--period", "4",
                "--with-metadata", "--typed-observations", "--number-mode", "decimal")
            self.assertEqual(rc, 0)
            result = json.loads(out)
            self.assertEqual(result["provenance"], {"provider": "BPS"})
            self.assertEqual(result["observations"][0]["value"], "9007199254740993.0")
            self.assertEqual(result["observations"][0]["value_kind"], "number")
            self.assertEqual(client.call_args.kwargs["number_mode"], "decimal")

    def test_coordinate_bounds_before_float_conversion(self):
        with self.assertRaises(ValueError):
            geo.in_indonesia_bbox(10**1000, 1)
