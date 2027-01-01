"""Offline CSV adapter for StatCore's public {method, params} contract.

No statistical computation, network access, or StatCore import occurs here.
The request contains selected numeric observations and must be kept private.
"""
from __future__ import annotations

import csv
import io
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

from . import __version__
from .currency import parse_machine_number, parse_number, parse_percent, parse_rupiah

# This is the most recent verified engine, not the engine actually used
# when preparing a request (preparation never imports StatCore).
STATCORE_VERSION = "1.2.0"
STATCORE_TESTED_VERSIONS = ("1.1.2", STATCORE_VERSION)
_LEGACY_ADAPTER_VERSIONS = ("0.3.0b1", "1.0.0rc1", "1.0.0", "1.0.1")
MAX_ROWS = 25_000
MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_SAFE_INTEGER = 2**53 - 1
METHODS = ("describe", "ci.mean", "ttest.one", "ttest.welch", "ttest.paired", "pearson", "spearman")
_SINGLE = frozenset(("describe", "ci.mean", "ttest.one", "ttest.welch"))
_NUMERIC = {"number": parse_number, "currency": parse_rupiah, "percent": parse_percent}


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _float(value: Decimal) -> float:
    """Require decimal round-trip and safe interoperable integral values.

    Shortest decimal round-trip is not exact binary arithmetic.  The statistical
    engine still uses float64; the adapter rejects obvious precision loss.
    """
    if not value.is_finite() or value.copy_abs() > Decimal("1e100"):
        raise ValueError("Numeric value outside adapter limits")
    if value == value.to_integral_value() and value.copy_abs() > MAX_SAFE_INTEGER:
        raise ValueError("Integer exceeds interoperable safe range")
    result = float(value)
    if not math.isfinite(result) or Decimal(str(result)) != value:
        raise ValueError("Decimal cannot round-trip through float64")
    if value and value.copy_abs() < Decimal("1e-150"):
        raise ValueError("Magnitude too small for adapter limits")
    return 0.0 if result == 0 else result


@dataclass(frozen=True)
class PreparedResearch:
    """Canonical two-file interchange; neither field is an anonymized dataset."""

    request: dict[str, Any]
    manifest: dict[str, Any]

    def request_json(self) -> str:
        value = _json(self.request)
        if sha256(value.encode("utf-8")).hexdigest() != self.manifest.get("request_sha256"):
            raise ValueError("Request differs from its preparation manifest")
        return value

    def manifest_json(self) -> str:
        self.request_json()
        return _json(self.manifest)


def _sequence(value: Sequence[str], expected: int, label: str) -> list[str]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{label} must be a sequence")
    result = list(value)
    if len(result) != expected or any(not isinstance(x, str) or not x.strip() for x in result):
        raise ValueError(f"{label} requires {expected} nonempty strings")
    if len(set(result)) != len(result):
        raise ValueError(f"{label} must be distinct")
    return result


def _options(method: str, alpha: float | None, alternative: str | None, mu: float | None) -> dict[str, Any]:
    out: dict[str, Any] = {"nan_policy": "raise"}
    if alpha is not None:
        if method == "describe" or type(alpha) not in (int, float) or not 0 < alpha < 1 or 1 - alpha == 1:
            raise ValueError("alpha is unsupported or outside the safe range (0, 1)")
        out["alpha"] = float(alpha)
    if alternative is not None:
        if method in ("describe", "ci.mean") or alternative not in ("two-sided", "less", "greater"):
            raise ValueError("alternative is unsupported or invalid")
        out["alternative"] = alternative
    if mu is not None:
        if method != "ttest.one" or type(mu) not in (int, float):
            raise ValueError("mu is supported only for the one-sample t-test")
        out["mu"] = _float(Decimal(str(mu)))
    return out


def prepare_csv(source: str | Path, *, method: str, columns: Sequence[str],
                input_number_format: str, rules: Mapping[str, str] | None = None,
                group_column: str | None = None, group_labels: Sequence[str] | None = None,
                missing: str = "raise", delimiter: str = ",", max_rows: int = MAX_ROWS,
                alpha: float | None = None, alternative: str | None = None,
                mu: float | None = None) -> PreparedResearch:
    """Prepare an explicit, bounded local CSV for the reviewed StatCore 1.1.2 and 1.2.0 contract.

    Missing rows may be omitted only by explicit policy. Invalid, nonfinite,
    unsafe numeric values, ambiguous headers, unknown categories and malformed
    rows always fail closed. Paired methods omit entire rows, never values
    independently. Unselected columns and source paths are not exported.
    """
    if method not in METHODS:
        raise ValueError("Unsupported research adapter method")
    selected = _sequence(columns, 1 if method in _SINGLE else 2, "columns")
    if input_number_format not in ("indonesian", "machine"):
        raise ValueError("Choose indonesian or machine input explicitly")
    if missing not in ("raise", "omit"):
        raise ValueError("missing must be raise or omit")
    if delimiter not in (",", ";", "|", "\t"):
        raise ValueError("Unsupported delimiter")
    if type(max_rows) is not int or not 1 <= max_rows <= MAX_ROWS:
        raise ValueError(f"max_rows must be between 1 and {MAX_ROWS}")
    if rules is not None and (not isinstance(rules, Mapping) or set(rules).difference(selected)):
        raise ValueError("Rules must refer only to selected columns")
    chosen = {name: (rules or {}).get(name, "number") for name in selected}
    if any(not isinstance(rule, str) or rule not in _NUMERIC for rule in chosen.values()):
        raise ValueError("Use number, currency, or percent rules")
    labels: list[str] = []
    if method == "ttest.welch":
        if not isinstance(group_column, str) or not group_column.strip() or group_column in selected or group_labels is None:
            raise ValueError("Welch requires a separate group column and exactly two ordered labels")
        labels = _sequence(group_labels, 2, "group_labels")
    elif group_column is not None or group_labels is not None:
        raise ValueError("Grouping applies only to ttest.welch")
    options = _options(method, alpha, alternative, mu)
    params = dict(options)
    # Read a bounded byte snapshot once; hashing and parsing see exactly the same file.
    with Path(source).open("rb") as stream:
        raw = stream.read(MAX_SOURCE_BYTES + 1)
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("CSV source exceeds 8 MiB")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV source must be UTF-8") from None
    reader = csv.reader(io.StringIO(content, newline=""), delimiter=delimiter, strict=True)
    try:
        header = next(reader, [])
        if not header or any(not x.strip() for x in header) or len(set(header)) != len(header):
            raise ValueError("CSV requires unique nonempty headers")
        required = selected + ([group_column] if group_column is not None else [])
        if any(name not in header for name in required):
            raise ValueError("Selected columns are absent from CSV header")
        indices = [header.index(name) for name in selected]
        gi = header.index(group_column) if group_column is not None else None
        a: list[float] = []
        b: list[float] = []
        omitted = 0
        rows = 0
        for rows, row in enumerate(reader, 1):
            if rows > max_rows:
                raise ValueError("CSV exceeds max_rows")
            if len(row) != len(header):
                raise ValueError(f"Wrong field count in data row {rows}")
            values: list[float] = []
            has_missing = False
            for name, index in zip(selected, indices):
                value = row[index]
                if not value.strip():
                    has_missing = True
                    continue
                try:
                    parsed = (parse_machine_number(value) if input_number_format == "machine"
                              else _NUMERIC[chosen[name]](value))
                    values.append(_float(parsed))
                except (ValueError, ArithmeticError, OverflowError):
                    raise ValueError(f"Invalid or unsafe numeric value in data row {rows}") from None
            group = row[gi] if gi is not None else None
            if gi is not None:
                if group is not None and not group.strip():
                    has_missing = True
                elif group not in labels:
                    raise ValueError(f"Unexpected group in data row {rows}")
            if has_missing:
                if missing == "raise":
                    raise ValueError(f"Missing selected value in data row {rows}")
                omitted += 1
                continue
            if gi is not None:
                (a if group == labels[0] else b).append(values[0])
            else:
                a.append(values[0])
                if len(values) == 2:
                    b.append(values[1])
    except csv.Error:
        raise ValueError("Malformed CSV data") from None
    minimum = 1 if method == "describe" else 3 if method in ("pearson", "spearman") else 2
    two = method not in _SINGLE or method == "ttest.welch"
    if len(a) < minimum or (two and len(b) < minimum):
        raise ValueError("Insufficient complete observations for selected method")
    if two:
        params.update(group_a=a, group_b=b)
    else:
        params["values"] = a
    request = {"method": method, "params": params}
    manifest = {
        "schema_version": "1.0", "indodatakit_version": __version__, "statcore_tested_version": STATCORE_VERSION,
        "source_sha256": sha256(raw).hexdigest(), "request_sha256": sha256(_json(request).encode("utf-8")).hexdigest(),
        "method": method, "options": options, "columns": [{"name": name, "rule": chosen[name]} for name in selected],
        "input_number_format": input_number_format, "delimiter": delimiter,
        "group_column": group_column, "group_labels": labels, "missing": missing, "max_rows": max_rows,
        "rows_read": rows, "rows_included": rows - omitted, "rows_omitted": omitted,
        "sample_sizes": {"A": len(a), **({"B": len(b)} if two else {})},
        "numeric_policy": "float64_decimal_roundtrip_safe_integer",
        "privacy": "private_local_artifacts_not_anonymized",
    }
    return PreparedResearch(request, manifest)


def _unique_json_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON fields")
    return result


def _read_research_json(path: str | Path) -> dict[str, Any]:
    """Read a bounded UTF-8 JSON object without echoing any private values."""
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_SOURCE_BYTES + 1)
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("Research JSON exceeds 8 MiB")
    try:
        result = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique_json_fields)
        if not isinstance(result, dict):
            raise ValueError("Expected JSON object")
        _json(result)  # Reject nonfinite values and non-serializable input.
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise ValueError("Invalid research JSON") from None
    return result


def verify_csv(source: str | Path, request: Mapping[str, Any],
               manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Reproduce a saved request from an explicit local CSV and its manifest.

    Supports the current adapter and the reviewed historical 0.3.0b1 and 1.0 formats. Verifies
    source bytes, selected options, canonical request and all manifest fields
    against a fresh preparation. Returns only versions and counts, never
    observations, column names or hashes. A match shows reproducibility, not
    authorship, authenticity or validity of statistical inference.
    """
    try:
        if not isinstance(request, Mapping) or not isinstance(manifest, Mapping):
            raise ValueError("Expected request and manifest objects")
        original_version = manifest.get("indodatakit_version")
        if original_version not in (*_LEGACY_ADAPTER_VERSIONS, __version__):
            raise ValueError("Unsupported adapter version")
        tested_version = "1.1.2" if original_version in _LEGACY_ADAPTER_VERSIONS else STATCORE_VERSION
        if manifest.get("schema_version") != "1.0" or manifest.get("statcore_tested_version") != tested_version:
            raise ValueError("Unsupported research contract")
        cols = manifest["columns"]
        opts = manifest["options"]
        if not isinstance(cols, list) or not isinstance(opts, dict):
            raise ValueError("Invalid preparation parameters")
        if not all(isinstance(col, dict) and set(col) == {"name", "rule"} for col in cols):
            raise ValueError("Invalid preparation columns")
        names = [col["name"] for col in cols]
        if not all(isinstance(name, str) for name in names):
            raise ValueError("Invalid preparation columns")
        if any(key not in {"nan_policy", "alpha", "alternative", "mu"} for key in opts):
            raise ValueError("Invalid preparation options")
        grouping = manifest["method"] == "ttest.welch"
        reproduced = prepare_csv(
            source, method=manifest["method"], columns=names,
            rules=dict(zip(names, [col["rule"] for col in cols])),
            input_number_format=manifest["input_number_format"],
            group_column=manifest["group_column"],
            group_labels=manifest["group_labels"] if grouping else None,
            missing=manifest["missing"], delimiter=manifest["delimiter"], max_rows=manifest["max_rows"],
            alpha=opts.get("alpha"), alternative=opts.get("alternative"), mu=opts.get("mu"),
        )
        # Recreate the historical metadata exactly rather than rewriting the
        # saved artifact with the current tested-engine designation.
        expected_manifest = dict(reproduced.manifest, indodatakit_version=original_version,
                                 statcore_tested_version=tested_version)
        if _json(dict(request)) != reproduced.request_json() or _json(dict(manifest)) != _json(expected_manifest):
            raise ValueError("Research request or manifest differs from reproduced input")
    except (KeyError, TypeError, ValueError, ArithmeticError, OverflowError, RecursionError, UnicodeError):
        raise ValueError("Research verification failed: invalid or inconsistent input") from None
    return {
        "valid": True, "schema_version": "1.0",
        "prepared_with": original_version, "verified_with": __version__,
        "rows_read": reproduced.manifest["rows_read"],
        "rows_included": reproduced.manifest["rows_included"],
        "rows_omitted": reproduced.manifest["rows_omitted"],
    }


def verify_bundle(source: str | Path, bundle: str | Path) -> dict[str, Any]:
    """Verify a saved UTF-8 bundle from the research command; no network calls."""
    obj = _read_research_json(bundle)
    if set(obj) != {"request", "manifest"}:
        raise ValueError("Expected research request and manifest")
    return verify_csv(source, obj["request"], obj["manifest"])


def verify_files(source: str | Path, request: str | Path, manifest: str | Path) -> dict[str, Any]:
    """Verify the two-file request/manifest representation."""
    return verify_csv(source, _read_research_json(request), _read_research_json(manifest))
