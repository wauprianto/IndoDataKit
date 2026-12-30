# IndoDataKit

[**Bahasa Indonesia**](https://github.com/wauprianto/IndoDataKit/blob/main/README.id.md) · **English** · [User guide](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md) · [Data sources](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md) · [Contribute](https://github.com/wauprianto/IndoDataKit/blob/main/CONTRIBUTING.md)

[![Tests](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/indodatakit)](https://pypi.org/project/indodatakit/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)
[![MIT](https://img.shields.io/badge/license-MIT-16826c)](https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE)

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

Use Python 3.10 or newer in a virtual environment. **The 0.1.0 Alpha is published on [PyPI](https://pypi.org/project/indodatakit/0.1.0/).** Install the reviewed version below. The source tree targets the 0.2.0b1 Beta candidate; see [release notes](docs/releases/0.2.0b1.md). Until that candidate is published, build it from the reviewed source checkout.

```bash
python -m pip install "indodatakit==0.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Expect `indodatakit 0.1.0` and a Jakarta Selatan record with Kemendagri code `3174`. For DataFrames use `python -m pip install "indodatakit[pandas]==0.1.0"`. The core has no third-party runtime dependencies.

### Install from GitHub

For the latest source and examples, start in an empty folder with Git installed.

```bash
git clone https://github.com/wauprianto/IndoDataKit.git
cd IndoDataKit
python -m pip install .
python -m indodatakit --version
python examples/clean_survey.py
```

Install `python -m pip install ".[pandas]"` for DataFrames. On Windows, `py` also works as the Python launcher. Without Git, [download the source](https://github.com/wauprianto/IndoDataKit/archive/refs/heads/main.zip), unzip it and run the last three commands inside the folder containing `pyproject.toml`.

## Beta: audit data before joining

The Beta candidate adds a machine-readable snapshot report, structural audit, and a reproducible join study using real bundled administrative records. Run these from the Beta checkout:

```bash
indodatakit dataset-info crosswalk
indodatakit audit-regions
python examples/region_join_audit.py
python tools/benchmark.py --rows 10000 100000
```

The audit checks checksums, unique IDs, parent alignment and all 552 supported crosswalk pairs; it counts ambiguous names without guessing. The bundled 2025 regional snapshot remains unchanged, not certified current. The optional BPS client adds bounded, opt-in retries and streaming observation decoding. See the [BPS terms](https://webapi.bps.go.id/developer/) before using your own registered application's key.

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

Run both commands from the repository root. The [synthetic sample](https://github.com/wauprianto/IndoDataKit/blob/main/src/indodatakit/data/sample.csv) deliberately contains errors. Use the [same schema](https://github.com/wauprianto/IndoDataKit/blob/main/examples/schema.json) in both commands.

```bash
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

Audit exits with code `1`. Row 4 contains an impossible date, an ambiguous place and a nonnumeric amount. The third row has a missing percentage. The second command writes a new CSV with blanks in these cells and prints counts by column. The default mode stops on the first invalid cell and preserves the previous output.

| Feature | Included in 0.1.0 |
| --- | --- |
| Local numbers | Exact decimals, rupiah, percentages, Indonesian multipliers and display formatting |
| Dates | Day-first dates, month names, WIB/WITA/WIT, 2026–2027 holidays and optional collective leave |
| Regions | 38 provinces, 514 regencies/cities, 7,285 districts and 83,762 villages/urban wards |
| Joining sources | BPS ↔ Kemendagri conversion for provinces and regencies/cities, explicit ambiguity handling |
| Text and contact data | Names of address components, RT/RW, phone numbers, yes/no responses, format checks and display masks |
| Tables | Row iterables, streaming CSV, pandas and a CLI with 17 cleaning rules |
| Public statistics | BPS domains, variables, periods, dynamic tables and offline observation decoding |
| Coordinates | Great-circle distances and a coarse geographic filter |

## Where to go next

- Read the [0.1.0 release notes](https://github.com/wauprianto/IndoDataKit/blob/main/docs/releases/0.1.0.md).
- Follow the [Python, CLI and pandas guide](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md) or [Indonesian guide](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.id.md).
- Run [a DataFrame analysis](https://github.com/wauprianto/IndoDataKit/blob/main/examples/pandas_survey.py) or [decode a synthetic BPS table](https://github.com/wauprianto/IndoDataKit/blob/main/examples/bps_offline.py).
- Check [dataset versions and limitations](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md) before combining reporting years.
- Read the [change log](https://github.com/wauprianto/IndoDataKit/blob/main/CHANGELOG.md), [contributing guide](https://github.com/wauprianto/IndoDataKit/blob/main/CONTRIBUTING.md) and [security notes](https://github.com/wauprianto/IndoDataKit/blob/main/SECURITY.md).

The project is independent of BPS and Kemendagri. Format checks cannot establish identity or ownership. Masks leave some characters visible. Use synthetic data in public issues.

Code is available under the [MIT License](https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE). The [data notices](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md) include attribution and separate source terms.
