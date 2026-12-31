"""Regressions for Beta b3 table precision, export integrity, and privacy."""

import csv
import tempfile
import unittest
from decimal import Decimal
from importlib.util import find_spec
from pathlib import Path

from indodatakit import clean, clean_csv, clean_records
from indodatakit.currency import parse_machine_number
from indodatakit.table import InvalidThresholdError


class NumericFormatTests(unittest.TestCase):
    def test_machine_input_explicit(self):
        self.assertEqual(clean.number("1.234"), Decimal("1234"))
        self.assertEqual(parse_machine_number("1.234"), Decimal("1.234"))
        for value in ("1,234", "Rp1.234", "1e3", "1.234%", "NaN", "Inf", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_machine_number(value)
        self.assertEqual(parse_machine_number("-1.2300"), Decimal("-1.2300"))

    def test_machine_records_percent_fraction_and_strict(self):
        result, report = clean_records(
            [{"number": "1.234", "amount": "5.50", "rate": "0.125"}],
            {"number": "number", "amount": "currency", "rate": "percent"},
            input_number_format="machine", max_invalid=0,
        )
        self.assertEqual(result, [{"number": Decimal("1.234"), "amount": Decimal("5.50"),
                                   "rate": Decimal("0.125")}])
        self.assertEqual(report.invalid, 0)

    def test_threshold_full_report_counts_invalid_cells_not_rows(self):
        rows = [{"x": "bad", "y": "bad"}, {"x": "2", "y": " "}]
        with self.assertRaises(InvalidThresholdError) as ctx:
            clean_records(rows, {"x": "number", "y": "number"}, errors="coerce", max_invalid=1)
        self.assertEqual(ctx.exception.report.rows, 2)
        self.assertEqual(ctx.exception.report.invalid, 2)
        self.assertEqual(ctx.exception.report.columns["y"].missing, 1)
        self.assertEqual(ctx.exception.max_invalid, 1)
        self.assertNotIn("bad", str(ctx.exception))
        _, report = clean_records(rows, {"x": "number", "y": "number"}, errors="coerce",
                                  max_invalid=2)
        self.assertEqual(report.invalid, 2)

    def test_invalid_options(self):
        for value in (True, -1, 1.2, "0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                clean_records([], {"x": "number"}, max_invalid=value)
        with self.assertRaises(ValueError):
            clean_records([], {"x": "number"}, input_number_format="auto")


class CSVIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src, self.first, self.second = [self.root / f"{name}.csv" for name in ("src", "first", "second")]

    def write_rows(self, rows):
        with self.src.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, delimiter=";").writerows(rows)

    def read_rows(self, path):
        with path.open(encoding="utf-8", newline="") as stream:
            return list(csv.reader(stream, delimiter=";"))

    def test_explicit_machine_roundtrip_preserves_numeric_values(self):
        self.write_rows([["id", "x", "amount", "rate"], ["001", "1,234", "Rp 1.250,50", "12,5%"],
                         ["002", "-0,123", "-1,234 jt", "-0,1%"]])
        schema = {"x": "number", "amount": "currency", "rate": "percent"}
        for first, second in ((self.src, self.first), (self.first, self.second)):
            report = clean_csv(first, second, schema, delimiter=";", max_invalid=0,
                               input_number_format="indonesian" if first == self.src else "machine")
            self.assertEqual(report.invalid, 0)
        self.assertEqual(self.read_rows(self.first), self.read_rows(self.second))
        self.assertEqual(self.read_rows(self.second)[1], ["001", "1.234", "1250.50", "0.125"])
        self.assertEqual(self.read_rows(self.second)[2], ["002", "-0.123", "-1234000", "-0.001"])

    def test_indonesian_export_roundtrip_including_percent(self):
        self.write_rows([["value", "rate"], ["1,234567890123456789012345678900", "12,345678900%"]])
        schema = {"value": "number", "rate": "percent"}
        for source, dest in ((self.src, self.first), (self.first, self.second)):
            clean_csv(source, dest, schema, delimiter=";", input_number_format="indonesian",
                      output_number_format="indonesian")
        self.assertEqual(self.read_rows(self.first), self.read_rows(self.second))
        self.assertEqual(self.read_rows(self.second)[1],
                         ["1,234567890123456789012345678900", "12,345678900%"])

    def test_threshold_preserves_previous_output_and_cleans_temp(self):
        self.write_rows([["x", "y"], ["bad", "bad"], ["2", " "]])
        schema = {"x": "number", "y": "number"}
        self.first.write_text("previous", encoding="utf-8")
        with self.assertRaises(InvalidThresholdError) as ctx:
            clean_csv(self.src, self.first, schema, delimiter=";", errors="coerce",
                      overwrite=True, max_invalid=1)
        self.assertEqual(ctx.exception.report.invalid, 2)
        self.assertEqual(self.first.read_text(encoding="utf-8"), "previous")
        self.assertFalse(list(self.root.glob(".indodatakit-*")))
        with self.assertRaises(InvalidThresholdError):
            clean_csv(self.src, self.second, schema, delimiter=";", errors="coerce", max_invalid=0)
        self.assertFalse(self.second.exists())
        with self.assertRaises(InvalidThresholdError):
            clean_csv(self.src, None, schema, delimiter=";", errors="coerce", max_invalid=1)

    def test_selected_columns_and_full_redaction(self):
        self.write_rows([["id", "email", "private", "numeric"], ["001", "abc@example.invalid", "private",
                                                                 "bad"]])
        report = clean_csv(self.src, self.first, {"email": "redact", "numeric": "number"},
                           delimiter=";", columns=("email", "id"), errors="coerce")
        self.assertEqual(report.invalid, 1)
        self.assertEqual(self.read_rows(self.first), [["email", "id"], ["[REDACTED]", "001"]])
        self.assertNotIn("private", self.first.read_text(encoding="utf-8"))
        self.assertEqual(clean.RULES["redact"]("PII"), "[REDACTED]")
        self.assertEqual(clean_records([{"x": None}], {"x": "redact"})[0], [{"x": None}])

    def test_allowlist_cannot_ignore_invalid_hidden_column(self):
        self.write_rows([["keep", "drop"], ["ok", "bad"]])
        with self.assertRaises(InvalidThresholdError):
            clean_csv(self.src, self.first, {"drop": "number"}, delimiter=";",
                      columns=["keep"], errors="coerce", max_invalid=0)
        self.assertFalse(self.first.exists())
        for names in ([], "keep", ["keep", "keep"], ["unknown"], ["keep", None]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                clean_csv(self.src, self.first, {"drop": "text"}, delimiter=";", columns=names)
        with self.assertRaises(ValueError):
            clean_csv(self.src, None, {"drop": "text"}, delimiter=";", columns=["keep"])

    def test_safe_export_unicode_control_and_compatibility_signs(self):
        self.write_rows([["id", "value", "amount"], ["001", "\u2066=1+1", "-12,5"],
                         ["002", "\u00a0\u202e﹢1", "-1"], ["003", "＝1", "2"],
                         ["004", "\u200eordinary", "-3"], ["005", "normal", "0"]])
        clean_csv(self.src, self.first, {"amount": "number"}, delimiter=";", spreadsheet_safe=True,
                  columns=["id", "value", "amount"])
        rows = self.read_rows(self.first)
        self.assertEqual([r[1] for r in rows[1:]], ["'\u2066=1+1", "'\u00a0\u202e﹢1",
                                                  "'＝1", "'\u200eordinary", "normal"])
        self.assertEqual([r[2] for r in rows[1:]], ["-12.5", "-1", "2", "-3", "0"])

    def test_selected_spreadsheet_header_collision(self):
        self.write_rows([["=id", "'=id", "value"], ["a", "b", "5"]])
        with self.assertRaisesRegex(ValueError, "collide"):
            clean_csv(self.src, self.first, {"value": "number"}, delimiter=";",
                      spreadsheet_safe=True, columns=["=id", "'=id"])
        self.assertFalse(self.first.exists())
        clean_csv(self.src, self.first, {"value": "number"}, delimiter=";",
                  spreadsheet_safe=True, columns=["=id", "value"])
        self.assertEqual(self.read_rows(self.first)[0], ["'=id", "value"])

    def test_invalid_output_number_format_is_rejected(self):
        self.write_rows([["x"], ["1"]])
        with self.assertRaises(ValueError):
            clean_csv(self.src, self.first, {"x": "number"}, delimiter=";", output_number_format="auto")
        self.assertFalse(self.first.exists())


@unittest.skipUnless(find_spec("pandas"), "optional pandas integration")
class PandasNullableTests(unittest.TestCase):
    def test_extension_types_and_all_valid_values_preserved(self):
        import pandas as pd
        from indodatakit.pandas import clean_dataframe

        df = pd.DataFrame({
            "signed": pd.Series([1, -2, pd.NA], dtype="Int64"),
            "unsigned": pd.Series([1, 2**64 - 1, pd.NA], dtype="UInt64"),
            "float": pd.Series([1.2, -3.5, pd.NA], dtype="Float32"),
            "float_native": pd.Series([1.2, -3.5, float("nan")], dtype="float32"),
            "bool": pd.Series([True, False, pd.NA], dtype="boolean"),
            "keep": pd.Series([1, 2, 3], dtype="Int64"),
        })
        df.index = [5, 5, 2]
        result, report = clean_dataframe(
            df, {"signed": "number", "unsigned": "currency", "float": "number",
                 "float_native": "number", "bool": "yes_no"},
            errors="coerce", max_invalid=0,
        )
        self.assertEqual(result.signed.tolist(), [Decimal("1"), Decimal("-2"), None])
        self.assertEqual(result.unsigned.tolist(), [Decimal("1"), Decimal(str(2**64 - 1)), None])
        self.assertEqual(result.float.tolist(), [Decimal("1.2"), Decimal("-3.5"), None])
        self.assertEqual(result.float_native.tolist(), result.float.tolist())
        self.assertEqual(result["bool"].tolist(), [True, False, None])
        self.assertTrue(result.keep.equals(df.keep))
        self.assertTrue(result.index.equals(df.index))
        self.assertEqual(str(df.signed.dtype), "Int64")
        self.assertEqual(report.rows, 3)
        for counts in report.columns.values():
            self.assertEqual((counts.valid, counts.invalid, counts.missing), (2, 0, 1))

    def test_object_scalars_nonfinite_and_missing(self):
        import numpy as np
        import pandas as pd
        from indodatakit.pandas import clean_dataframe

        df = pd.DataFrame({"x": pd.Series([np.int64(7), np.uint64(2**64 - 1),
                                          np.float32(1.2), Decimal("1.2"), Decimal("sNaN"),
                                          Decimal("NaN"), Decimal("Infinity"), np.float32("inf"),
                                          np.nan, None, pd.NA, np.bool_(True)], dtype=object)})
        result, report = clean_dataframe(df, {"x": "number"}, errors="coerce")
        self.assertEqual(result.x.tolist(), [Decimal("7"), Decimal(str(2**64 - 1)),
                                             Decimal("1.2"), Decimal("1.2")] + [None] * 8)
        self.assertEqual((report.columns["x"].valid, report.columns["x"].missing,
                          report.columns["x"].invalid), (4, 4, 4))
        self.assertEqual(report.columns["x"].invalid_rows, [5, 7, 8, 12])

    def test_dataframe_machine_and_threshold(self):
        import pandas as pd
        from indodatakit.pandas import clean_dataframe

        frame = pd.DataFrame({"rate": ["0.125", "12,5%", pd.NA]})
        result, report = clean_dataframe(frame, {"rate": "percent"}, input_number_format="machine",
                                         errors="coerce", max_invalid=1)
        self.assertEqual(result.rate.tolist(), [Decimal("0.125"), None, None])
        self.assertEqual(report.invalid, 1)
        with self.assertRaises(InvalidThresholdError):
            clean_dataframe(frame, {"rate": "percent"}, input_number_format="machine",
                            errors="coerce", max_invalid=0)
        self.assertEqual(frame.rate.tolist()[:2], ["0.125", "12,5%"])


if __name__ == "__main__":
    unittest.main()
