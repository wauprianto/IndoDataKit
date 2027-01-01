# IndoDataKit

**Indonesian data, clean and ready for research.**

[**Bahasa Indonesia**](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/README.id.md) · **English** · [User guide](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/guide.en.md) · [Data sources](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/DATA_SOURCES.md) · [Contribute](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/CONTRIBUTING.md)

[![Main branch tests](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![PyPI releases](https://img.shields.io/pypi/v/indodatakit)](https://pypi.org/project/indodatakit/#history)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)
[![MIT](https://img.shields.io/badge/license-MIT-16826c)](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/LICENSE)

IndoDataKit is an independent, open-source Python toolkit for cleaning, validating and joining Indonesian data with reproducible workflows. Work with survey responses, transactions, CSV files or pandas DataFrames, convert BPS ↔ Kemendagri regional identifiers, and prepare research inputs for [StatCore](https://github.com/wauprianto/StatCore). The core runs offline with no third-party dependencies; only the explicitly called optional BPS Web API client uses the network.

**91,599 regional records · 552 upper-level BPS crosswalk pairs · 18 cleaning rules · 7 research request methods**

[PyPI package](https://pypi.org/project/indodatakit/) · [GitHub releases](https://github.com/wauprianto/IndoDataKit/releases) · [Compatibility policy](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/compatibility.md) · [Report a security issue](https://github.com/wauprianto/IndoDataKit/security/policy)

## Quick start

```python
from indodatakit import clean

clean.currency("Rp1.250.000,50")   # Decimal('1250000.50')
clean.date("17 Agustus 2026")      # '2026-08-17'
clean.phone("0812-3456-7890")      # '+6281234567890'
clean.province("Jabar")            # 'Jawa Barat'
clean.bps_to_kemendagri("3171")    # '3174'
```

## Installation

[IndoDataKit 1.0.0 Stable](https://pypi.org/project/indodatakit/1.0.0/) established the first major stable API/CLI contract. The 1.1.0 candidate keeps the cleaning engine and reference data unchanged while adding validated StatCore 1.2.0 interoperability alongside 1.1.2, historical research replay, BPS precision warnings and an optional soft request budget. Publication requires fresh release checks. For the current published stable release, use `python -m pip install --upgrade indodatakit`. To reproduce this release's examples, pin the version below. Previous releases remain available.

```bash
python -m pip install "indodatakit==1.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Expect `indodatakit 1.1.0` and a Jakarta Selatan record with Kemendagri code `3174`. The core uses only the standard library. For DataFrames, install `python -m pip install "indodatakit[pandas]==1.1.0"`.

Python 3.10+ is supported; release CI currently exercises 3.10, 3.12, 3.13 and 3.14; the optional StatCore integration requires Python 3.11+. See the [release history](https://pypi.org/project/indodatakit/#history) to install an older version explicitly.

## What IndoDataKit provides

| Feature | Included in 1.0 |
| --- | --- |
| Local numbers | Exact decimals, rupiah, percentages, Indonesian multipliers and display formatting |
| Dates | Day-first dates, month names, WIB/WITA/WIT, 2026–2027 holidays and optional collective leave |
| Regions | 38 provinces, 514 regencies/cities, 7,285 districts and 83,762 villages/urban wards |
| Joining sources | BPS ↔ Kemendagri conversion for provinces and regencies/cities, ambiguity checks and a mapping audit |
| Text and contact data | Names of address components, RT/RW, phone numbers, yes/no responses, format checks and display masks |
| Tables | Row iterables, streaming CSV, pandas and a CLI with 18 cleaning rules |
| Public statistics | BPS domains, variables, periods, dynamic tables, opt-in bounded retries and streaming observation decoding |
| Coordinates | Great-circle distances and a coarse geographic filter |
| Reproducible research | Seven StatCore request shapes, selected columns, checksum manifests and local replay verification |

## Audit regional codes before joining data

Both commands run offline after installing the matching package.

```bash
python -m indodatakit dataset-info crosswalk
python -m indodatakit audit-regions
```

The first command reports the sources and checksum for 552 BPS ↔ Kemendagri pairs (province and regency/city level only). The second checks 91,599 regional records, their parent codes and all 552 mappings. Expect `"valid": true` and `"missing_mappings": 0` for the reviewed 2025-derived snapshot. All 91,599 administrative codes and 552 upper-level BPS codes match the independently inspected official documents; four village labels have corrections and old spellings remain searchable. The runtime audit itself checks internal consistency, not legal status or real-time boundaries.

The [protected 1.0 RC1 BPS live verification](https://github.com/wauprianto/IndoDataKit/actions/runs/53092057407) validated 34 domain IDs, 10 period IDs and 70 numeric observations decoded in Decimal mode, with credential-free provenance. This is historical evidence for the unchanged BPS client in the 1.0 series, not continuous monitoring or comprehensive coverage of BPS tables. Counts can change. Follow the [BPS terms](https://webapi.bps.go.id/developer/) and use your own registered API key.

## Run the examples for this release

The scripts and sample schema require the matching source files. For this release, clone its tag with Git or [download the ZIP](https://github.com/wauprianto/IndoDataKit/archive/refs/tags/v1.1.0.zip). If using the ZIP, extract it and start with `python examples/clean_survey.py` in the folder containing `pyproject.toml`.

```bash
git clone --branch v1.1.0 --depth 1 https://github.com/wauprianto/IndoDataKit.git
cd IndoDataKit
python examples/clean_survey.py
python examples/region_join_audit.py
python examples/bps_offline.py
python tools/benchmark.py --rows 10000 100000
```

To install from source, run `python -m pip install .` or `python -m pip install ".[pandas]"` from the tagged source folder. On Windows, you can use `py` in place of `python`.

The join study finds 205 pairs with different codes. In 174 cases, joining on the same digits would select the wrong region. The BPS example uses synthetic data and needs no key.

## Research integration with StatCore

Prepare a transparent local request for seven statistical methods, with explicit locale, column selection, complete-case policy and a source/request checksum manifest. StatCore is a separate optional engine (Python 3.11+); no new core dependencies or network access are required for preparation. The request contains individual numeric observations; keep it private. The adapter never selects a method or asserts that assumptions are satisfied.

```bash
indodatakit research survey.csv --method describe --columns amount --rules currency --input-number-format indonesian --output request > request.json
statcore run --input request.json
```

Install `statcore-labs==1.2.0` separately before replay (1.1.2 is also reviewed; retain the exact engine version for repeatable results). Read the [research guide](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/research.en.md) for manifest verification, limitations and a public regional case study.

Verify a saved research bundle against the original local source before replaying it. The check reproduces the request and manifest, not authorship or statistical validity.

```bash
indodatakit research survey.csv --method describe --columns amount --rules currency --input-number-format indonesian --output bundle > research.json
indodatakit research-verify survey.csv --bundle research.json
```

See the [compatibility policy](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/compatibility.md).

## Catch incorrect joins

In the included snapshot, `3171` refers to South Jakarta in BPS codes and Central Jakarta in Kemendagri codes. Specify the system when looking up a code. If a name could mean several places, inspect the matches.

```python
from indodatakit.region import by_code, search

place = by_code("3171", system="bps")
print(place.name, place.kemendagri)  # Kota Administrasi Jakarta Selatan 3174

for item in search("Bandung", level="regency"):
    print(item.name, item.bps)
# Kabupaten Bandung 3204
# Kota Bandung 3273
```

`clean.regency("Bandung")` raises `AmbiguousRegionError`. Use `"Kota Bandung"` or `"Kab. Bandung"` once the source confirms which one was intended.

## Try a reproducible CSV audit

Run both commands from the repository root. The [synthetic sample](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/src/indodatakit/data/sample.csv) deliberately contains errors. Use the [same schema](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/schema.json) in both commands.

```bash
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

Audit exits with code `1`. Row 4 contains an impossible date, an ambiguous place and a nonnumeric amount. The third row has a missing percentage. The second command writes a new CSV with blanks in these cells and prints counts by column. The default mode stops on the first invalid cell and preserves the previous output.



## Safer numeric interchange

Specify whether incoming text uses Indonesian decimals or machine-formatted fixed-point decimals. Do not feed a machine-formatted export back into the Indonesian parser. A strict invalid budget preserves an earlier destination if the threshold is exceeded. This example expects a machine-formatted `amount` column and exports only the explicitly selected columns.

```bash
indodatakit csv input.csv output.csv --schema schema.json --input-number-format machine --max-invalid 0 --errors coerce --columns id amount
```

See the user guide for percentage fractions and optional Indonesian output. Masks are not anonymization; use the `redact` rule or column allowlists to minimize exported identifiers.

## Reliability and release integrity

- Offline core; BPS API access is explicit and requires your own key. The bundled regional reference is a reviewed 2025-derived snapshot, not a live registry.
- Cross-version API and CLI contract tests, property-based tests, platform and pandas-version checks, and strict package validation run in [CI](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml).
- Published distributions use protected GitHub Actions Trusted Publishing, with checksums, package provenance and runtime dependency audits. See [1.0.0 release run](https://github.com/wauprianto/IndoDataKit/actions/runs/53100532062) and [publishing checklist](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/publishing.md).
- For privacy, redact or explicitly select columns, review spreadsheet-safe exports, and keep research artifacts private. These controls do not establish anonymity or statistical validity.

## Where to go next

- Read the release notes for [1.1.0](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/releases/1.1.0.md), [1.0.1](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.0.1), [1.0.0](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.0.0), [0.2.0](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0), [RC1](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0rc1), [Beta 0.2.0b3](https://github.com/wauprianto/IndoDataKit/blob/v0.2.0b3/docs/releases/0.2.0b3.md), [Research Beta 0.3.0b1](https://pypi.org/project/indodatakit/0.3.0b1/) or [Alpha 0.1.0](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/releases/0.1.0.md).
- Follow the [Python, CLI and pandas guide](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/guide.en.md) or [Indonesian guide](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/docs/guide.id.md).
- Run [a DataFrame analysis](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/pandas_survey.py) or [decode a synthetic BPS table](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/bps_offline.py).
- Check [dataset versions and limitations](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/DATA_SOURCES.md) before combining reporting years.
- Read the [change log](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/CHANGELOG.md), [contributing guide](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/CONTRIBUTING.md) and [security notes](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/SECURITY.md).

The project is independent of BPS and Kemendagri. Format checks cannot establish identity or ownership. Masks leave some characters visible. Use synthetic data in public issues.

Code is available under the [MIT License](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/LICENSE). The [data notices](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/DATA_SOURCES.md) include attribution and separate source terms.
