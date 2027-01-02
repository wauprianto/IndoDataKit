# IndoDataKit user guide

[English](guide.en.md) · [Bahasa Indonesia](guide.id.md) · [Install](../README.md) · [Data versions](../DATA_SOURCES.md)

Run these examples from the repository root after installation. Read phone numbers and region IDs as strings to preserve leading zeros.

## 1. Choose a rule

Call `clean.date(value)` or use the same rule name in a JSON schema. Standalone functions raise `ValueError` on unsupported input. The table interfaces handle missing values separately.

| Rule | Input | Result |
| --- | --- | --- |
| `currency` | `(Rp 1.250,50)` | `Decimal('-1250.50')` |
| `number` | `1.234,5` | `Decimal('1234.5')` |
| `percent` | `12,5%` | `Decimal('0.125')` |
| `date` | `17 Agustus 2026` | `2026-08-17` |
| `datetime` | `17/8/2026 08:30 WITA` | `2026-08-17T08:30:00+08:00` |
| `province` | `Jateng` | `Jawa Tengah` |
| `regency` | `Kab. Bogor` | `Kabupaten Bogor` |
| `bps_to_kemendagri` | `3171` | `3174` |
| `kemendagri_to_bps` | `31.74` | `3171` |
| `address` | `Jl. Melati No. 1` | `Jalan Melati Nomor 1` |
| `postal_code` | `40123` | `'40123'` |
| `phone` | `0812-3456-7890` | `+6281234567890` |
| `text` | `Bali    Barat` | `Bali Barat` |
| `yes_no` | `tdk` | `False` |
| `mask_email` | `demo@example.invalid` | `d***@example.invalid` |
| `mask_phone` | `0812-3456-7890` | `+62*******7890` |
| `mask_nik` | `9999992902000001` | `************0001` |
| `redact` | `demo@example.invalid` | `[REDACTED]` |

### Decimals and dates

```python
from decimal import Decimal
from indodatakit import clean, format_number, format_rupiah, parse_date, format_date

assert clean.currency("Rp 2,5 juta") == Decimal("2500000")
assert clean.number("1.234") == 1234
assert clean.number("1,234") == Decimal("1.234")
assert format_number(Decimal("12.345"), decimals=2) == "12,35"
assert format_rupiah("1500,5", decimals=2) == "Rp1.500,50"
assert parse_date("17/8/2026").weekday() == 0
assert format_date("2026-08-17", weekday=True) == "Senin, 17 Agustus 2026"
```

Text uses Indonesian separators. A dot groups three digits. A comma separates the fraction. Use a Python number or `Decimal` for machine-formatted data. The rupiah parser accepts Rp, IDR, accounting parentheses, a whole-amount `,-` ending, and rb/ribu, jt/juta, miliar/milyar and triliun. An isolated `M` is ambiguous and rejected. Percentages require a percent sign. Formatting rounds ties away from zero to 0–20 decimal places.

Numeric dates use day first and four year digits, except ISO YYYY-MM-DD. Named months accept Indonesian abbreviations. A supplied weekday is checked. Use `dates.parse_datetime` for an aware datetime with an explicit WIB, WITA or WIT suffix.

## 2. Clean a survey and inspect failures

```python
import json
from pathlib import Path
from indodatakit import clean_records, clean_csv
from indodatakit.datasets import rows

schema = json.loads(Path("examples/schema.json").read_text(encoding="utf-8"))
result, report = clean_records(rows("sample"), schema, errors="coerce")
assert report.rows == 4 and report.invalid == 3
assert report.columns["persen"].missing == 1
assert report.columns["kab_kota"].invalid_rows == [4]
assert result[3]["kab_kota"] is None

audit = clean_csv("src/indodatakit/data/sample.csv", None, schema, errors="coerce")
assert report == audit
print(json.dumps(report.as_dict(), indent=2))
```

Each record maps column names to values. Only mapped columns change. A missing column, unknown rule, duplicate CSV header or malformed row always stops processing. Reports count valid, missing and invalid cells per selected column. `invalid` counts cells across columns. `invalid_rows` retains at most the first 20 one-based data row positions per column, excluding the header. Reports omit raw cell contents.

| Setting | Behavior |
| --- | --- |
| `errors="raise"` | Default. Stop with `CellError` containing the row, column and rule. |
| `errors="coerce"` | Replace invalid cells with `None` or a CSV blank. Inspect the report before analysis. |
| `None`, `""` | Count as missing. Whitespace-only input also counts. Zero remains valid. |
| `destination=None` | Audit without writing an output file. |

CSV input is UTF-8 with an optional BOM. For semicolon-separated files set `delimiter=";"`. Comma, tab and pipe are also supported. Output numbers use a decimal point and no grouping. Read these back with `Decimal` directly. Output is staged in the destination directory, which must already exist. The default uses a hard link to avoid overwriting another file. On filesystems without hard links, choose another filesystem or explicitly allow replacement with `overwrite=True`. The input itself cannot be the destination.

For spreadsheet use, opt in with `clean_csv(..., spreadsheet_safe=True)` or the CLI flag `--spreadsheet-safe`. Formula-like **text** (including headers and untouched text columns) gets a leading apostrophe; parsed numbers, including negative amounts, stay numeric. The default CSV preserves the original text. This option changes the exported text and may add apostrophes to telephone numbers beginning with +. It is a mitigation, not a guarantee across spreadsheet programs; import untrusted CSV fields as text, and do not re-use spreadsheet-safe output as an unmodified data interchange file.

### pandas

```python
from indodatakit.pandas import clean_dataframe, load_dataset

source = load_dataset("sample")
frame, report = clean_dataframe(source, {"nominal": "currency", "provinsi": "province"}, errors="coerce")
assert source.loc[0, "provinsi"] == "Jabar"
assert frame.loc[0, "provinsi"] == "Jawa Barat"
print(frame.groupby("provinsi")["nominal"].count())
```

For the current stable release use `python -m pip install -U "indodatakit[pandas]"`. For these examples, pin `python -m pip install "indodatakit[pandas]==1.1.0"`. For a local source build, run `python -m pip install ".[pandas]"` from the repository root.

For your CSV, choose `pd.read_csv(path, dtype="string", keep_default_na=False)`. The result preserves the index and untouched columns. Selected columns use object dtype to keep decimals and `None`. pandas nulls count as missing. The original frame is unchanged.

### Explicit format and guarded output

Numeric rules can use `input_number_format="machine"` for signed fixed-point decimal text with a dot and no grouping, sign suffix, currency unit, exponent or percent sign. Machine percentages are already fractional values. The Indonesian default accepts the existing local notation and a percent sign where required. For CSV, `output_number_format="indonesian"` restores comma decimals and adds the percent sign for percentages; machine output remains the default. Do not rerun other transforms (including regional code conversion and masks) on already transformed fields without checking the schema.

`max_invalid` is a bound on invalid **cells**, not rows; if exceeded, it raises InvalidThresholdError, carries the report and does not commit CSV output. Missing cells remain distinct. The CLI prints the report and exits 1 for this threshold. `columns` is an explicit ordered export allowlist, but the full selected schema is still validated before output. `redact` replaces nonmissing cell contents with a constant and leaves missing values missing. Full redaction of selected fields does not anonymize a dataset by itself. `spreadsheet_safe=True` remains opt-in and is not a complete spreadsheet security boundary.

```python
from indodatakit import clean_records

result, report = clean_records(
    [{"amount": "1.234", "fraction": "0.125", "contact": "demo@example.invalid"}],
    {"amount": "number", "fraction": "percent", "contact": "redact"},
    input_number_format="machine",
    errors="coerce",
    max_invalid=0,
)
assert str(result[0]["amount"]) == "1.234"
assert str(result[0]["fraction"]) == "0.125"
assert result[0]["contact"] == "[REDACTED]"
```

## 3. Resolve a place before joining

```python
from indodatakit.region import by_code, children, convert_code, lineage, resolve, search

city = resolve("Kota Bandung", level="regency")
district = resolve("Sukasari", level="district", parent=city)
ward = by_code("32.73.01.1001", system="kemendagri")
assert ward in children(district)
assert [r.name for r in lineage(ward)] == ["Jawa Barat", "Kota Bandung", "Sukasari", "Sukarasa"]
assert convert_code("3171", source="bps", target="kemendagri") == "3174"
assert len(search("Bandung", level="regency", partial=True)) == 3
```

Levels are `province`, `regency` (including cities), `district` and `village` (including urban wards). `children()` lists provinces. The optional `parent` accepts any ancestor record. `resolve` requires a unique match. Catch `AmbiguousRegionError` and inspect `.candidates` if needed. Partial search is for discovery only. Records expose `name`, `level`, `kemendagri`, `bps` and `parent_id`. The parent ID always uses Kemendagri. Only the first two levels have BPS IDs. Missing conversions raise an error.

`datasets.rows(name)` streams string dictionaries and `datasets.load(name)` returns a list. Choose `provinces`, `regencies`, `districts`, `villages`, `crosswalk`, `holidays`, `sample` or `village_label_corrections`. The index is built on the first search at each level. For a single pass over villages use `rows` to save memory.

Version 1.1.0 preserves the previous spellings of four corrected names as historical aliases. Lookups return the reviewed label and the same code. Always compare the snapshot and source vintage when exchanging data.

```python
from indodatakit.region import by_code, resolve

parent = by_code("110714", system="kemendagri")
old_name = resolve("Mesjid Gogos", level="village", parent=parent)
current = by_code("1107142046", system="kemendagri")
assert old_name == current
assert current.name == "Mesjid Gogo"
```

### Versioned reference snapshots

Run `indodatakit snapshot-manifest` to obtain the current r2 manifest. Select `--snapshot indodatakit-regions-2025-r1` for the exact historical manifest or dataset metadata. The historical CSV bytes can be reconstructed using `reference.snapshot_csv_bytes`, not the default `datasets.rows`. A local snapshot directory has its own manifest.json and five regional CSVs. `validate-snapshot` checks local hashes and structural relationships before `diff-snapshots` compares two validated snapshots. Transitions across code changes require explicit reviewed evidence; there is no automatic historical inference. See [dataset provenance](dataset-provenance.md).

## 4. Calendar, addresses and validation

```python
from indodatakit import address, geo, holidays, phone, text, validation

item = address.parse_address("Jl. Mawar No.7 RT 2/RW 5, Bandung 40123")
assert (item.rt, item.rw, item.postal_code) == ("002", "005", "40123")
assert text.tokenize("Anak-anak, belajar!") == ["anak-anak", "belajar"]
assert text.clean_text("  IYA ", lowercase=True) == "iya"
assert phone.local_phone("+6281234567890") == "081234567890"
assert validation.is_valid_phone("081234567890", mobile_only=True)
assert validation.is_valid_postal_code("40123")
assert validation.is_valid_email("demo@example.invalid")
assert holidays.is_holiday("17 Agustus 2026")
assert holidays.business_days("2026-12-21", "2026-12-28", include_leave=True) == 3
assert geo.in_indonesia_bbox(-6.2, 106.8)
assert 100 < geo.haversine_km(-6.2, 106.8, -6.91, 107.61) < 130
```

`holidays.calendar(year)` lists national holidays in 2026 and 2027. Include collective leave with `include_leave=True`. `is_business_day` assumes Monday through Friday. `business_days` includes the start and excludes the end. All included days, and the start of an empty interval, must be in the supported years. An exclusive end of 2028-01-01 is valid for an interval entirely in 2027. The rectangular coordinate filter includes sea and neighboring countries. Distances use a spherical Earth model.

Address parsing recognizes common labels and a possible trailing five-digit postal code. The phone rule accepts common mobile and geographic formats starting with 0, 62 or +62. It does not check live service or operator allocations. `validation.is_valid_nik` checks length, nonzero region blocks, date pattern and serial only. Email and postal checks are syntactic. See [privacy notes](../SECURITY.md) before exporting.

## 5. BPS Web API

The [offline example](../examples/bps_offline.py) needs no key. For live requests supply `BPS_API_KEY` through your environment or secret manager. Obtain your own key from the [BPS portal](https://webapi.bps.go.id/developer/). Follow the [API guide](https://webapi.bps.go.id/documentation/) and choose IDs returned by the service.

```python
from indodatakit.bps import BPSClient, observations, ATTRIBUTION

client = BPSClient(lang="ind", timeout=20, retries=2, max_retry_wait=10, request_budget=45)
domains = client.domains("prov")
variables = client.variables(domain="0000", page=1)
periods = client.periods(145, domain="0000", page=1)
raw = client.data(variable=145, period=100, domain="0000")
table = observations(raw)
print(ATTRIBUTION)
```

The example uses IDs from BPS documentation. Availability can change. Use the period ID from the catalog. `iter_variables(max_pages=100)` checks page order, stable pagination metadata, unique variable IDs, and the declared total when present; it raises on premature termination, inconsistency, duplicates, or exceeding the page limit. Consume the entire iterator successfully before treating the catalog as complete. `periods(..., page=2)` and `indodatakit bps periods --variable 145 --page 2` select the requested period page. `observations` supports dynamic JSON tables with five ID dimensions. It keeps IDs and labels, emits only observed keys and rejects ambiguous splits. Network and payload errors raise `BPSError`. Raw methods return dictionaries. Responses are limited to 32 MiB and redirects are disabled. Save the domain, IDs, retrieval date, metadata and source attribution with your analysis.

### Reliability and attribution

Retries default to zero; opt in to at most three extra attempts for transient HTTP or transport errors. The per-attempt socket timeout is 0–120 seconds; the cumulative retry-wait budget is 0–60 seconds. A Retry-After delay exceeding that budget causes a failure, rather than an early retry. Invalid payloads, authentication errors and TLS errors are not retried. `BPSError.status_code` and `retryable` describe errors without exposing credentials. Optional `request_budget` (0 < seconds ≤ 600) uses a monotonic clock, limits new attempts and retry waits, and checks after response chunks and decoding. It is a soft budget per HTTP request, not across catalog pages, and cannot preempt blocked DNS, TLS, or socket operations. For a hard wall-clock limit across an entire workflow use an external process supervisor, as the protected live-smoke workflow does. No assigned BPS rate limit is implied. Make requests only when permitted by your application's quota.

`iter_observations(raw)` avoids allocating the full output list; earlier rows may be emitted before a later malformed key fails. `observations` retains the complete-list interface. For CLI requests, `--timeout`, `--retries`, `--max-retry-wait`, and `--request-budget` configure the same policy, and the required attribution is printed to stderr while stdout remains JSON.

Display the BPS attribution in applications using these data, use the registered application's own credential, preserve source metadata, and obtain BPS permission if using the WebAPI commercially. The client and project are independent of BPS. See the [official terms](https://webapi.bps.go.id/developer/).

### Precise values, complete catalogs and provenance

Set `number_mode="decimal"` on BPSClient for exact JSON fractions/exponents represented by Decimal in Python; default float preserves its legacy output types, but emits one credential-free `BPSPrecisionWarning` per affected decode when the decimal value changes on a shortest-decimal float round-trip (including underflow to zero); ordinary 0.1 does not trigger it. Treat the warning as an error or use Decimal mode for loss-sensitive analysis. Integers and strings are preserved. `observations(payload, typed=True)` validates finite numeric, text or null values and text/null labels, and returns `value_kind`. Do not interpret dash, blank or numeric-looking text as a missing value or number without the indicator's actual metadata. CLI Decimal values serialize as strings to avoid losing precision.

`iter_domains`, `iter_variables`, and `iter_periods` check page order, declared counts and totals, duplicate IDs, page and item budgets. Complete iteration is required before treating a catalog as validated. Use bounded calls consistent with the BPS terms. The following commands require a registered application key, and the sample IDs are only examples. They should not be run solely to test local functionality.

```bash
indodatakit bps periods --variable 145 --all-pages --max-pages 10 --max-items 1000
indodatakit bps data --variable 145 --period 100 --number-mode decimal --with-metadata
indodatakit bps data --variable 145 --period 100 --number-mode decimal --with-metadata --typed-observations
```

Use `data_with_metadata` to retain the original decoded payload and separate credential-free provenance (source, IDs, language, timestamp, number mode, float round-trip-loss count, response byte SHA-256 and attribution). The digest is for received bytes, not re-serialized JSON. With both CLI flags the output contains provenance and typed observations only; keep raw payload/metadata separately for reproducibility.

[The 1.1.0 BPS check on 1 January 2027](https://github.com/wauprianto/IndoDataKit/actions/runs/53109902176) covered 34 domain IDs, 10 period IDs and 70 numeric observations. It describes the requests made that day. Check current catalogs, quotas and attribution before a new retrieval.

## 6. Command line

```bash
indodatakit --help
indodatakit clean currency "1,5 juta"
indodatakit clean date "17 Agustus 2026"
indodatakit region "Bandung" --level regency
indodatakit region 3171 --system bps
indodatakit region Sukarasa --level village --parent 327301
indodatakit holidays 2027 --include-leave
indodatakit dataset provinces
indodatakit dataset-info crosswalk
indodatakit audit-regions
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

`python -m indodatakit` works as an alternative launcher. Omit the final value of `clean` to read one line from stdin. Use `--delimiter tab` for TSV. `dataset` writes JSON Lines. `region` and `holidays` write JSON arrays. `bps variables --domain 0000` requires the environment key. Exit codes are `0` for success, `1` for audit findings or an empty name search, and `2` for a processing error. A successful coerce export exits `0` even if invalid cells were cleared, unless the optional invalid-cell budget is exceeded (exit `1`, no output committed).

## Research adapter

See the [StatCore integration guide](research.en.md) for the local request contract and public reference-data case study.
