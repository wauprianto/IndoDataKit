import csv
import io
import json
from contextlib import redirect_stdout, redirect_stderr
from decimal import Decimal
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from indodatakit import CellError, clean_csv, clean_records, datasets
from indodatakit.cli import main

_SCHEMA = {"nominal": "currency", "tanggal": "date", "kab_kota": "regency", "persen": "percent"}


class RecordTests(unittest.TestCase):
    def test_report(self):
        records = datasets.load("sample")
        result, report = clean_records(iter(records), _SCHEMA, errors="coerce")
        self.assertEqual(report.rows, 4)
        self.assertEqual(report.invalid, 3)
        self.assertEqual(report.columns["persen"].missing, 1)
        self.assertEqual(report.columns["tanggal"].invalid_rows, [4])
        self.assertIsNone(result[3]["nominal"])
        self.assertEqual(result[0]["nominal"], Decimal("1250000.50"))
        self.assertEqual(result[0]["id"], "A01")
        self.assertEqual(records[0]["nominal"], "Rp1.250.000,50")
        for column in report.columns.values():
            self.assertEqual(column.valid + column.missing + column.invalid, 4)

    def test_redacted_errors(self):
        rows = [{"contact": "private-value"}] * 25
        with self.assertRaises(CellError) as ctx:
            clean_records(rows, {"contact": "mask_phone"})
        self.assertNotIn("private-value", str(ctx.exception))
        self.assertEqual((ctx.exception.row, ctx.exception.column), (1, "contact"))
        result, report = clean_records(rows, {"contact": "mask_phone"}, errors="coerce")
        self.assertEqual(report.invalid, 25)
        self.assertEqual(len(report.columns["contact"].invalid_rows), 20)
        self.assertNotIn("private-value", str(report.as_dict()))
        self.assertTrue(all(item["contact"] is None for item in result))

    def test_schema_errors(self):
        for schema in ({}, [], {"x": "bad"}, {"x": 1}, {"absent": "date"}, {"": "text"}):
            with self.assertRaises(ValueError):
                clean_records([{"x": "1"}], schema, errors="coerce")
        with self.assertRaises(ValueError):
            clean_records([], _SCHEMA, errors="ignore")

    def test_blank_and_zero(self):
        records, report = clean_records([{"a": " "}, {"a": None}, {"a": 0}], {"a": "number"})
        self.assertEqual([r["a"] for r in records], [None, None, 0])
        self.assertEqual(report.columns["a"].missing, 2)


class CSVTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "in.csv"
        self.dest = self.root / "out.csv"
        self.src.write_text("id;total\n001;Rp10.000,15\n002;bad\n", encoding="utf-8-sig")
        self.schema = {"total": "currency"}

    def test_stream(self):
        report = clean_csv(self.src, self.dest, self.schema, delimiter=";", errors="coerce")
        with self.dest.open(encoding="utf-8", newline="") as f:
            self.assertEqual(list(csv.reader(f, delimiter=";")), [["id", "total"], ["001", "10000.15"], ["002", ""]])
        self.assertEqual(report.invalid, 1)
        self.assertEqual(clean_csv(self.src, None, self.schema, delimiter=";", errors="coerce"), report)

    def test_failed_write_is_atomic(self):
        self.dest.write_text("unchanged", encoding="utf-8")
        with self.assertRaises(CellError):
            clean_csv(self.src, self.dest, self.schema, delimiter=";", overwrite=True)
        self.assertEqual(self.dest.read_text(encoding="utf-8"), "unchanged")
        self.assertFalse(list(self.root.glob(".indodatakit-*")))
        with self.assertRaises(FileExistsError):
            clean_csv(self.src, self.dest, self.schema, delimiter=";")
        with self.assertRaises(ValueError):
            clean_csv(self.src, self.src, self.schema, delimiter=";", overwrite=True)

    def test_overwrite(self):
        self.dest.write_text("previous", encoding="utf-8")
        clean_csv(self.src, self.dest, self.schema, errors="coerce", overwrite=True, delimiter=";")
        self.assertNotIn("previous", self.dest.read_text(encoding="utf-8"))

    def test_invalid_layout(self):
        for raw in ("", "id,total,total\n1,2,3", ",total\n1,2", "id,total\n1,2,3", "id,total\n1",
                    'id,total\n"broken,10', "a,b\n"):
            self.src.write_text(raw, encoding="utf-8")
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                clean_csv(self.src, self.dest, self.schema, errors="coerce")
            self.assertFalse(self.dest.exists())
        with self.assertRaises(ValueError):
            clean_csv(self.src, self.dest, self.schema, delimiter="\n")

    def test_quoted_multiline(self):
        self.src.write_bytes(b'id,total\r\n"first\nline",10\r\nnext,broken')
        report = clean_csv(self.src, None, self.schema, errors="coerce")
        self.assertEqual(report.columns["total"].invalid_rows, [2])


@unittest.skipUnless(find_spec("pandas"), "optional pandas integration")
class PandasTests(unittest.TestCase):
    def test_preserve_index_and_types(self):
        import pandas as pd
        from indodatakit.pandas import clean_dataframe
        df = pd.DataFrame({"amt": ["Rp10.000", pd.NA, float("nan"), "bad"], "n": [1, 2, 3, 4]},
                          index=[5, 5, 1, 3])
        result, report = clean_dataframe(df, {"amt": "currency"}, errors="coerce")
        self.assertTrue(result.index.equals(df.index))
        self.assertTrue(result.n.equals(df.n))
        self.assertEqual(result.amt.tolist(), [Decimal(10000), None, None, None])
        self.assertEqual(report.invalid, 1)
        self.assertEqual(report.columns["amt"].missing, 2)
        self.assertEqual(df.amt.iloc[0], "Rp10.000")

    def test_same_semantics_as_records(self):
        from indodatakit.pandas import clean_dataframe, load_dataset
        df = load_dataset("sample")
        a, report = clean_dataframe(df, _SCHEMA, errors="coerce")
        b, other = clean_records(datasets.rows("sample"), _SCHEMA, errors="coerce")
        self.assertEqual(report, other)
        self.assertEqual(a.to_dict(orient="records"), b)

    def test_reject_duplicate_columns(self):
        import pandas as pd
        from indodatakit.pandas import clean_dataframe
        with self.assertRaises(ValueError):
            clean_dataframe(pd.DataFrame(columns=["x", "x"]), {"x": "text"})


class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            rc = main(list(args))
        return rc, stdout.getvalue().strip(), stderr.getvalue().strip()

    def test_single(self):
        self.assertEqual(self.run_cli("clean", "currency", "2,5 jt"), (0, "2500000", ""))
        with patch("sys.stdin", io.StringIO("17 Agustus 2026\n")):
            self.assertEqual(self.run_cli("clean", "date"), (0, "2026-08-17", ""))
        code, out, err = self.run_cli("clean", "mask_email", "sensitive")
        self.assertEqual((code, out), (2, ""))
        self.assertNotIn("sensitive", err)

    def test_reference(self):
        self.assertEqual(len(json.loads(self.run_cli("region", "Bandung", "--level", "regency")[1])), 2)
        self.assertEqual(self.run_cli("region", "ABC", "--level", "province")[0], 1)
        self.assertEqual(json.loads(self.run_cli("region", "3171", "--system", "bps")[1])[0]["kemendagri"], "3174")
        self.assertEqual(len(json.loads(self.run_cli("holidays", "2026", "--include-leave")[1])), 25)
        self.assertEqual(len(self.run_cli("dataset", "provinces")[1].splitlines()), 38)

    def test_audit_csv(self):
        with TemporaryDirectory() as tmp:
            src, schema, dest = (Path(tmp) / name for name in ("in.csv", "schema.json", "out.csv"))
            src.write_text("x\ninvalid\n", encoding="utf-8")
            schema.write_text('{"x":"date"}', encoding="utf-8")
            code, out, _ = self.run_cli("audit", str(src), "--schema", str(schema))
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["invalid"], 1)
            self.assertEqual(self.run_cli("csv", str(src), str(dest), "--schema", str(schema))[0], 2)
            self.assertFalse(dest.exists())
            self.assertEqual(self.run_cli("csv", str(src), str(dest), "--schema", str(schema),
                                          "--errors", "coerce")[0], 0)
            self.assertTrue(dest.exists())
            schema.write_text('{"x":"date","x":"number"}', encoding="utf-8")
            self.assertEqual(self.run_cli("audit", str(src), "--schema", str(schema))[0], 2)
