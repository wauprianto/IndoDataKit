"""Shared schema engine for iterables, CSV streams and pandas."""

import csv
import unicodedata
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from .clean import RULES
from .currency import parse_machine_number


@dataclass
class Counts:
    valid: int = 0
    missing: int = 0
    invalid: int = 0
    invalid_rows: list[int] = field(default_factory=list)


@dataclass
class Report:
    rows: int
    columns: dict[str, Counts]

    @property
    def invalid(self) -> int:
        return sum(c.invalid for c in self.columns.values())

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "invalid": self.invalid}


class CellError(ValueError):
    """The original cell value is deliberately omitted."""

    def __init__(self, row: int, column: str, rule: str):
        self.row, self.column, self.rule = row, column, rule
        super().__init__(f"Invalid {rule} in data row {row}, column {column!r}")


class InvalidThresholdError(ValueError):
    """A full cleaning report exceeded the caller's maximum invalid cells."""

    def __init__(self, report: Report, max_invalid: int):
        self.report = report
        self.max_invalid = max_invalid
        super().__init__(f"{report.invalid} invalid cells exceed max_invalid={max_invalid}")


_NUMBER_FORMATS = ("indonesian", "machine")
_NUMERIC_RULES = frozenset(("number", "currency", "percent"))


def _check_number_format(value: str) -> None:
    if value not in _NUMBER_FORMATS:
        raise ValueError("Number format must be indonesian or machine")


def _check_max_invalid(value: int | None) -> None:
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError("max_invalid must be a nonnegative integer or None")


def _validate(schema: Mapping[str, str], errors: str, fields: Iterable[str] | None = None) -> None:
    if errors not in ("raise", "coerce"):
        raise ValueError("errors must be raise or coerce")
    if not isinstance(schema, Mapping) or not schema:
        raise ValueError("Supply at least one column-to-rule mapping")
    for col, rule in schema.items():
        if not isinstance(col, str) or not col.strip() or not isinstance(rule, str) or rule not in RULES:
            raise ValueError("Expected nonempty column names and supported cleaning rules")
    if fields is not None:
        absent = set(schema).difference(fields)
        if absent:
            raise ValueError(f"Missing columns {sorted(absent)}")


class _Cleaner:
    def __init__(self, schema: Mapping[str, str], errors: str,
                 fields: Iterable[str] | None = None, *,
                 input_number_format: str = "indonesian",
                 max_invalid: int | None = None):
        _validate(schema, errors, fields)
        _check_number_format(input_number_format)
        _check_max_invalid(max_invalid)
        self.schema = dict(schema)
        self.errors = errors
        self.input_number_format = input_number_format
        self.max_invalid = max_invalid
        self.report = Report(0, {key: Counts() for key in self.schema})

    def finalize(self) -> Report:
        if self.max_invalid is not None and self.report.invalid > self.max_invalid:
            raise InvalidThresholdError(self.report, self.max_invalid)
        return self.report

    def apply(self, record: Mapping[str, Any]) -> dict[str, Any]:
        self.report.rows += 1
        position = self.report.rows
        result = dict(record)
        for col, rule in self.schema.items():
            if col not in record:
                raise ValueError(f"Missing column {col!r} in data row {position}")
            value = record[col]
            count = self.report.columns[col]
            if value is None or (isinstance(value, str) and not value.strip()):
                result[col] = None
                count.missing += 1
                continue
            try:
                if self.input_number_format == "machine" and rule in _NUMERIC_RULES:
                    # Machine percentages are already fractions, never divided
                    # by 100 a second time.
                    result[col] = parse_machine_number(value)
                else:
                    result[col] = RULES[rule](value)
            except ValueError:
                if self.errors == "raise":
                    raise CellError(position, col, rule) from None
                result[col] = None
                count.invalid += 1
                if len(count.invalid_rows) < 20:
                    count.invalid_rows.append(position)
            else:
                count.valid += 1
        return result


def clean_records(records: Iterable[Mapping[str, Any]], schema: Mapping[str, str], *,
                  errors: str = "raise", input_number_format: str = "indonesian",
                  max_invalid: int | None = None) -> tuple[list[dict[str, Any]], Report]:
    """Return copies plus counts. Data row numbers are one-based, excluding header.

    Choose machine input explicitly for dot-decimal numbers and already scaled
    percentage fractions. Never infer locale. max_invalid optionally rejects
    a completed batch whose invalid cell count is above the threshold.
    """
    cleaner = _Cleaner(schema, errors, input_number_format=input_number_format,
                       max_invalid=max_invalid)
    result = [cleaner.apply(record) for record in records]
    return result, cleaner.finalize()


def _records(reader: csv.DictReader) -> Iterator[dict[str, str]]:
    for position, row in enumerate(reader, 1):
        if None in row or None in row.values():
            raise ValueError(f"Wrong field count in data row {position}")
        yield row


# Normalize only one character for detection, never alter the supplied text.
# NFKC also recognizes fullwidth and small compatibility signs.
def _spreadsheet_text(value: str) -> str:
    saw_control = False
    for char in value:
        category = unicodedata.category(char)
        if category in ("Cc", "Cf"):
            saw_control = True
            continue
        if char.isspace():
            continue
        if saw_control or unicodedata.normalize("NFKC", char) in {"=", "+", "@", "-", "−"}:
            return "'" + value
        return value
    return "'" + value if saw_control else value


def _csv_value(value: Any, spreadsheet_safe: bool, output_number_format: str,
               rule: str | None = None) -> Any:
    # Parsed negative numbers are not untrusted text, even in spreadsheet mode.
    if isinstance(value, Decimal):
        if output_number_format == "indonesian":
            if rule == "percent":
                parts = value.as_tuple()
                value = Decimal((parts.sign, parts.digits, int(parts.exponent) + 2))
                return format(value, "f").replace(".", ",") + "%"
            return format(value, "f").replace(".", ",")
        return format(value, "f")
    if spreadsheet_safe and isinstance(value, str):
        return _spreadsheet_text(value)
    return value


def _export_columns(columns: Sequence[str] | None, headers: Sequence[str]) -> list[str]:
    if columns is None:
        return list(headers)
    if isinstance(columns, (str, bytes)) or not isinstance(columns, Sequence):
        raise ValueError("columns must be a sequence of header names")
    selected = list(columns)
    if not selected or any(not isinstance(col, str) or col not in headers for col in selected):
        raise ValueError("Choose nonempty columns from the CSV header")
    if len(set(selected)) != len(selected):
        raise ValueError("Export columns must be unique")
    return selected


def clean_csv(source: str | Path, destination: str | Path | None, schema: Mapping[str, str], *,
              errors: str = "raise", delimiter: str = ",", overwrite: bool = False,
              spreadsheet_safe: bool = False, input_number_format: str = "indonesian",
              output_number_format: str = "machine", max_invalid: int | None = None,
              columns: Sequence[str] | None = None) -> Report:
    """Stream a UTF-8 CSV, or audit only if destination is None.

    Process the complete file before placing output at the destination.
    spreadsheet_safe prefixes formula-like text in all columns and headers
    with an apostrophe. This changes exported text; the default is unchanged.
    Import untrusted data as text and follow the spreadsheet's security guidance.
    The default source is Indonesian and the default numeric export is machine
    decimal. Choose matching input_number_format before re-reading numeric
    output. Machine percentages are fractions. Indonesian output uses comma
    decimals and explicit percent signs. This does not make all nonnumeric
    transformations idempotent (notably regional code conversion and masking).

    max_invalid rejects the complete result before placing output. columns is
    an explicit export allowlist; audit/validation still checks all schema
    columns. Redact or exclude identifying fields before sharing.
    """
    _check_number_format(input_number_format)
    _check_number_format(output_number_format)
    _check_max_invalid(max_invalid)
    if destination is None and columns is not None:
        raise ValueError("columns requires an output destination")
    if type(spreadsheet_safe) is not bool:
        raise ValueError("spreadsheet_safe must be a boolean")
    src = Path(source)
    dest = Path(destination) if destination is not None else None
    if delimiter not in (",", ";", "\t", "|"):
        raise ValueError("Use comma, semicolon, tab or pipe as delimiter")
    if dest is not None:
        if src.resolve() == dest.resolve() or (dest.exists() and dest.samefile(src)):
            raise ValueError("Source and destination must differ")
        if dest.exists() and not overwrite:
            raise FileExistsError("Destination already exists")
    temp = None
    try:
        with src.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
            headers = reader.fieldnames
            if not headers or any(not h.strip() for h in headers) or len(set(headers)) != len(headers):
                raise ValueError("CSV requires unique, nonempty column names")
            cleaner = _Cleaner(schema, errors, headers,
                               input_number_format=input_number_format,
                               max_invalid=max_invalid)
            if dest is None:
                for record in _records(reader):
                    cleaner.apply(record)
                return cleaner.finalize()

            selected = _export_columns(columns, headers)
            export_headers = [_spreadsheet_text(h) for h in selected] if spreadsheet_safe else selected
            if len(set(export_headers)) != len(export_headers):
                raise ValueError("Spreadsheet-safe header names collide")
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent, newline="",
                                    delete=False, prefix=".indodatakit-") as out:
                temp = Path(out.name)
                writer = csv.writer(out, delimiter=delimiter, lineterminator="\r\n")
                writer.writerow(export_headers)
                for record in _records(reader):
                    cleaned = cleaner.apply(record)
                    writer.writerow([_csv_value(cleaned[key], spreadsheet_safe, output_number_format,
                                                cleaner.schema.get(key)) for key in selected])
        report = cleaner.finalize()
        if overwrite:
            temp.replace(dest)
        else:
            # Atomic create-if-absent, including when another writer wins a race.
            dest.hardlink_to(temp)
        return report
    except csv.Error:
        raise ValueError("Malformed CSV") from None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
