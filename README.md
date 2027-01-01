# IndoDataKit

[**Bahasa Indonesia**](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/README.id.md) · **English** · [User guide](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/guide.en.md) · [Data sources](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/DATA_SOURCES.md) · [Contribute](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/CONTRIBUTING.md)

[![Main branch tests](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![PyPI releases](https://img.shields.io/pypi/v/indodatakit?include_prereleases)](https://pypi.org/project/indodatakit/#history)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)
[![MIT](https://img.shields.io/badge/license-MIT-16826c)](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/LICENSE)

Clean Indonesian survey responses, transaction exports and administrative codes with Python, pandas or a terminal. The core runs offline with the Python standard library. Only the optional BPS Web API client makes network requests.

```python
from indodatakit import clean

clean.currency("Rp1.250.000,50")   # Decimal('1250000.50')
clean.date("17 Agustus 2026")      # '2026-08-17'
clean.phone("0812-3456-7890")      # '+6281234567890'
clean.province("Jabar")            # 'Jawa Barat'
clean.bps_to_kemendagri("3171")    # '3174'
```

## Installation

**IndoDataKit 1.0.0rc1** is the first 1.0 release candidate, built on [0.3.0b1 Beta](https://pypi.org/project/indodatakit/0.3.0b1/) and [0.2.0 Stable](https://pypi.org/project/indodatakit/0.2.0/). It freezes the reviewed compatibility surface and adds local research replay verification. Until this candidate is listed on PyPI, install from reviewed source (`python -m pip install .`). The exact pre-release pin below applies after approved registry publication. Prefer 0.2.0 for stable use; 1.0.0 final has not been released.

```bash
python -m pip install "indodatakit==1.0.0rc1"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Expect `indodatakit 1.0.0rc1` and a Jakarta Selatan record with Kemendagri code `3174`. The core uses only the standard library. For DataFrames, install `python -m pip install "indodatakit[pandas]==1.0.0rc1"`.

To keep [Alpha 0.1.0](https://pypi.org/project/indodatakit/0.1.0/), use `python -m pip install "indodatakit==0.1.0"` or `python -m pip install "indodatakit[pandas]==0.1.0"` instead. The audit commands below require 0.2.0 or a compatible pre-release.

## Audit regional codes before joining data

Both commands run offline after installing the matching package.

```bash
python -m indodatakit dataset-info crosswalk
python -m indodatakit audit-regions
```

The first command reports the sources and checksum for 552 BPS ↔ Kemendagri pairs (province and regency/city level only). The second checks 91,599 regional records, their parent codes and all 552 mappings. Expect `"valid": true` and `"missing_mappings": 0` for the reviewed 2025-derived snapshot. All 91,599 administrative codes and 552 upper-level BPS codes match the independently inspected official documents; four village labels have corrections and old spellings remain searchable. The runtime audit itself checks internal consistency, not legal status or real-time boundaries.

The [protected RC1 BPS live verification](https://github.com/wauprianto/IndoDataKit/actions/runs/53052634513) validated 34 domain IDs, 10 period IDs and 70 numeric observations decoded in Decimal mode, with credential-free provenance. This is evidence for the unchanged RC1 client, not continuous monitoring or comprehensive coverage of BPS tables. Counts can change. Follow the [BPS terms](https://webapi.bps.go.id/developer/) and use your own registered API key.

## Run the examples for this release

The scripts and sample schema require the source files. Use the reviewed checkout before publication; after the release tag exists, get the matching tag with Git or [download the ZIP](https://github.com/wauprianto/IndoDataKit/archive/refs/tags/v1.0.0rc1.zip). If using the ZIP, extract it and start with `python examples/clean_survey.py` in the folder containing `pyproject.toml`.

```bash
git clone --branch v1.0.0rc1 --depth 1 https://github.com/wauprianto/IndoDataKit.git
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

Install `statcore-labs==1.1.2` separately before replay. Read the [research guide](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/research.en.md) for manifest verification, limitations and a public regional case study.

Verify a saved research bundle against the original local source before replaying it. The check reproduces the request and manifest, not authorship or statistical validity.

```bash
indodatakit research survey.csv --method describe --columns amount --rules currency --input-number-format indonesian --output bundle > research.json
indodatakit research-verify survey.csv --bundle research.json
```

See the [compatibility policy](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/compatibility.md).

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

Run both commands from the repository root. The [synthetic sample](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/src/indodatakit/data/sample.csv) deliberately contains errors. Use the [same schema](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/examples/schema.json) in both commands.

```bash
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

Audit exits with code `1`. Row 4 contains an impossible date, an ambiguous place and a nonnumeric amount. The third row has a missing percentage. The second command writes a new CSV with blanks in these cells and prints counts by column. The default mode stops on the first invalid cell and preserves the previous output.

| Feature | Included in 1.0.0rc1 |
| --- | --- |
| Local numbers | Exact decimals, rupiah, percentages, Indonesian multipliers and display formatting |
| Dates | Day-first dates, month names, WIB/WITA/WIT, 2026–2027 holidays and optional collective leave |
| Regions | 38 provinces, 514 regencies/cities, 7,285 districts and 83,762 villages/urban wards |
| Joining sources | BPS ↔ Kemendagri conversion for provinces and regencies/cities, ambiguity checks and a mapping audit |
| Text and contact data | Names of address components, RT/RW, phone numbers, yes/no responses, format checks and display masks |
| Tables | Row iterables, streaming CSV, pandas and a CLI with 18 cleaning rules |
| Public statistics | BPS domains, variables, periods, dynamic tables, opt-in bounded retries and streaming observation decoding |
| Coordinates | Great-circle distances and a coarse geographic filter |

## Safer numeric interchange

Specify whether incoming text uses Indonesian decimals or machine-formatted fixed-point decimals. Do not feed a machine-formatted export back into the Indonesian parser. A strict invalid budget preserves an earlier destination if the threshold is exceeded. This example expects a machine-formatted `amount` column and exports only the explicitly selected columns.

```bash
indodatakit csv input.csv output.csv --schema schema.json --input-number-format machine --max-invalid 0 --errors coerce --columns id amount
```

See the user guide for percentage fractions and optional Indonesian output. Masks are not anonymization; use the `redact` rule or column allowlists to minimize exported identifiers.

## Where to go next

- Read the release notes for [1.0.0rc1](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/releases/1.0.0rc1.md), [0.2.0](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0), [RC1](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0rc1), [Beta 0.2.0b3](https://github.com/wauprianto/IndoDataKit/blob/v0.2.0b3/docs/releases/0.2.0b3.md), [Research Beta 0.3.0b1](https://pypi.org/project/indodatakit/0.3.0b1/) or [Alpha 0.1.0](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/releases/0.1.0.md).
- Follow the [Python, CLI and pandas guide](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/guide.en.md) or [Indonesian guide](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/docs/guide.id.md).
- Run [a DataFrame analysis](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/examples/pandas_survey.py) or [decode a synthetic BPS table](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/examples/bps_offline.py).
- Check [dataset versions and limitations](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/DATA_SOURCES.md) before combining reporting years.
- Read the [change log](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/CHANGELOG.md), [contributing guide](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/CONTRIBUTING.md) and [security notes](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/SECURITY.md).

The project is independent of BPS and Kemendagri. Format checks cannot establish identity or ownership. Masks leave some characters visible. Use synthetic data in public issues.

Code is available under the [MIT License](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/LICENSE). The [data notices](https://github.com/wauprianto/IndoDataKit/blob/v1.0.0rc1/DATA_SOURCES.md) include attribution and separate source terms.
