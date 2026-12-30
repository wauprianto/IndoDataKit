"""Shared schema engine for iterables, CSV streams and pandas."""

import csv
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from .clean import RULES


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
    def __init__(self, schema: Mapping[str, str], errors: str, fields: Iterable[str] | None = None):
        _validate(schema, errors, fields)
        self.schema = dict(schema)
        self.errors = errors
        self.report = Report(0, {key: Counts() for key in self.schema})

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
                  errors: str = "raise") -> tuple[list[dict[str, Any]], Report]:
    """Return copies plus counts. Data row numbers are one-based, excluding header."""
    cleaner = _Cleaner(schema, errors)
    return [cleaner.apply(record) for record in records], cleaner.report


def _records(reader: csv.DictReader) -> Iterator[dict[str, str]]:
    for position, row in enumerate(reader, 1):
        if None in row or None in row.values():
            raise ValueError(f"Wrong field count in data row {position}")
        yield row


_FORMULA_LIKE = re.compile(r"^[\s\ufeff\u200b]*[=+@\-\uFF1D\uFF0B\uFF0D\uFF20]")
_LEADING_CONTROL = re.compile(r"^[ \ufeff\u200b]*[\t\r\n]")


def _spreadsheet_text(value: str) -> str:
    # Opt-in output adaptation: preserve content as text; CSV quoting alone
    # does not prevent spreadsheet applications from interpreting formulas.
    if _FORMULA_LIKE.match(value) or _LEADING_CONTROL.match(value):
        return "'" + value
    return value


def _csv_value(value: Any, spreadsheet_safe: bool) -> Any:
    # Do not prefix parsed numeric values, including negative Decimal values.
    if isinstance(value, Decimal):
        return format(value, "f")
    if spreadsheet_safe and isinstance(value, str):
        return _spreadsheet_text(value)
    return value


def clean_csv(source: str | Path, destination: str | Path | None, schema: Mapping[str, str], *,
              errors: str = "raise", delimiter: str = ",", overwrite: bool = False,
              spreadsheet_safe: bool = False) -> Report:
    """Stream a UTF-8 CSV, or audit only if destination is None.

    Process the complete file before placing output at the destination.
    spreadsheet_safe prefixes formula-like text in all columns and headers
    with an apostrophe. This changes exported text; the default is unchanged.
    Import untrusted data as text and follow the spreadsheet's security guidance.
    """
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
            cleaner = _Cleaner(schema, errors, headers)
            if dest is None:
                for record in _records(reader):
                    cleaner.apply(record)
                return cleaner.report

            export_headers = [_spreadsheet_text(h) for h in headers] if spreadsheet_safe else headers
            if len(set(export_headers)) != len(export_headers):
                raise ValueError("Spreadsheet-safe header names collide")
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent, newline="",
                                    delete=False, prefix=".indodatakit-") as out:
                temp = Path(out.name)
                writer = csv.writer(out, delimiter=delimiter, lineterminator="\r\n")
                writer.writerow(export_headers)
                for record in _records(reader):
                    cleaned = cleaner.apply(record)
                    writer.writerow([_csv_value(cleaned[key], spreadsheet_safe) for key in headers])
        if overwrite:
            temp.replace(dest)
        else:
            # Atomic create-if-absent, including when another writer wins a race.
            dest.hardlink_to(temp)
        return cleaner.report
    except csv.Error:
        raise ValueError("Malformed CSV") from None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
