# IndoDataKit

**Clean Indonesian numbers, check regional codes and audit CSV files offline with Python.**

[![PyPI](https://img.shields.io/pypi/v/indodatakit)](https://pypi.org/project/indodatakit/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)](https://pypi.org/project/indodatakit/1.1.0/)
[![Main branch tests](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![MIT](https://img.shields.io/badge/license-MIT-16826c)](https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE)
[![Sponsor Prian](https://img.shields.io/badge/Sponsor-%40wauprianto-bf3989)](https://github.com/sponsors/wauprianto)

[**Bahasa Indonesia**](https://github.com/wauprianto/IndoDataKit/blob/main/README.id.md) · [Python, CLI and pandas](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md) · [Data sources](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md) · [Support this work](https://github.com/wauprianto/IndoDataKit/blob/main/docs/support.md)

**What does `3171` mean?** In the bundled reference it means South Jakarta in the BPS system and Central Jakarta in the Kemendagri system. A join on matching digits would silently assign records to the wrong city. IndoDataKit lets you check the code system before you join.

The same toolkit parses rupiah, dates and percentages, reports invalid cells and prepares reproducible statistical inputs. The core uses only the Python standard library. Only an explicit call to the optional BPS Web API client needs network access.

## Install 1.1.0

[PyPI](https://pypi.org/project/indodatakit/1.1.0/) · [GitHub release](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.1.0) · [Release notes and checks](https://github.com/wauprianto/IndoDataKit/blob/main/docs/releases/1.1.0.md)

Use Python 3.10+ in a virtual environment. For DataFrames, install `python -m pip install "indodatakit[pandas]==1.1.0"` instead.

```bash
python -m pip install "indodatakit==1.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Expect `indodatakit 1.1.0` and a South Jakarta record with Kemendagri code `3174`. This release adds warnings for loss of decimal precision in BPS float mode and a soft time budget for requests. It preserves the 2025-derived regional snapshot.

## Try the offline rules

```python
from decimal import Decimal
from indodatakit import clean
from indodatakit.region import by_code

assert clean.currency("Rp1.250.000,50") == Decimal("1250000.50")
assert clean.number("1,234") == Decimal("1.234")
assert clean.number("1.234") == 1234
assert clean.date("17 Agustus 2026") == "2026-08-17"
assert clean.province("Jabar") == "Jawa Barat"

print(by_code("3171", system="bps").name)          # Kota Administrasi Jakarta Selatan
print(by_code("3171", system="kemendagri").name)   # Kota Administrasi Jakarta Pusat
assert clean.bps_to_kemendagri("3171") == "3174"
```

Keep IDs as strings. If a name is ambiguous, inspect the candidates before choosing a code. `clean.regency("Bandung")` raises `AmbiguousRegionError` because the city and regency are separate places.

## Check the regional reference

```bash
python -m indodatakit dataset-info crosswalk
python -m indodatakit audit-regions
```

| Check on `indodatakit-regions-2025-r2` | Result |
| --- | ---: |
| Regional records across four administrative levels | 91,599 |
| BPS ↔ Kemendagri pairs for provinces and regencies/cities | 552 |
| Pairs with different codes | 205 |
| Of those, codes that would match a different region by equal digits | 174 |
| Missing mappings at the two supported levels | 0 |

The 91,599 records cover 38 provinces, 514 regencies/cities, 7,285 districts and 83,762 villages/urban wards. District and village records have **no BPS crosswalk**. The audit checks internal consistency. For a particular reporting year, review the [source periods and corrections](https://github.com/wauprianto/IndoDataKit/blob/main/docs/dataset-provenance.md) before using the snapshot.

## Audit a survey before exporting it

Use the [tagged examples](https://github.com/wauprianto/IndoDataKit/tree/v1.1.0/examples) and [synthetic CSV](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/src/indodatakit/data/sample.csv). Clone the tag below or [extract the ZIP](https://github.com/wauprianto/IndoDataKit/archive/refs/tags/v1.1.0.zip) and run the scripts from the directory containing `pyproject.toml`.

```bash
git clone --branch v1.1.0 --depth 1 https://github.com/wauprianto/IndoDataKit.git
cd IndoDataKit
python examples/clean_survey.py
python examples/region_join_audit.py
python examples/bps_offline.py
```

```bash
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
```

**Expected exit code 1.** An impossible date, an ambiguous region and a nonnumeric amount account for three invalid cells in data row 4. The missing percentage in row 3 is counted separately. Inspect the report before deciding whether to correct, reject or clear these cells.

```bash
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

This writes a new file with blanks for missing and invalid cells. Use a fresh output path. To stop an export when any invalid cell is found, add `--max-invalid 0`. The default output uses a decimal point. When reading that format back, set `--input-number-format machine` and apply only the rules that still match the exported fields.

## Work with StatCore

IndoDataKit prepares seven request types. [StatCore](https://github.com/wauprianto/StatCore) performs the analysis separately on Python 3.11+. The [1.1.0 CI run](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) tested StatCore **1.1.2 and 1.2.0**. StatCore 1.2.1 is a later patch outside that release matrix. The example pins 1.2.0 so you can reproduce the reviewed combination.

From the same checkout, count districts per regency/city using the bundled public reference.

```bash
python -m pip install "statcore-labs==1.2.0"
python examples/research_region_case.py
```

West Java has 27 regencies/cities in this snapshot, with a median of 26 districts. Central Java has 35, with a median of 17. These figures describe administrative structure. For your own CSV, follow the [worked Welch example and verification steps](https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.en.md). Requests contain individual observations. Keep them private and check the study design yourself.

## Guides and release evidence

| Task | Where to look |
| --- | --- |
| Choose among 18 cleaning rules, audit CSV or use pandas | [User guide](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md) · [DataFrame example](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/pandas_survey.py) |
| Parse WIB/WITA/WIT, check the 2026–2027 calendar or mask contact details | [Dates, addresses and validation](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md#4-calendar-addresses-and-validation) · [Privacy limits](https://github.com/wauprianto/IndoDataKit/blob/main/SECURITY.md) |
| Retrieve BPS data with your own key | [BPS client and attribution](https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md#5-bps-web-api) · [Offline example](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/bps_offline.py) |
| Review an upgrade | [Compatibility](https://github.com/wauprianto/IndoDataKit/blob/main/docs/compatibility.md) · [Changelog](https://github.com/wauprianto/IndoDataKit/blob/main/CHANGELOG.md) · [PyPI release run](https://github.com/wauprianto/IndoDataKit/actions/runs/53115869482) |

The [protected BPS check on 1 January 2027](https://github.com/wauprianto/IndoDataKit/actions/runs/53109902176) verified 34 domain IDs, 10 period IDs and 70 numeric observations on the 1.1.0 commit. Its scope was one run. Catalogs, quotas and service availability can change.

## Support IndoDataKit

[**Sponsor Prian on GitHub**](https://github.com/sponsors/wauprianto) to help review regional data changes, maintain offline tests and write practical guides in English and Indonesian. [See examples of the work](https://github.com/wauprianto/IndoDataKit/blob/main/docs/support.md) or [contribute a synthetic test case](https://github.com/wauprianto/IndoDataKit/blob/main/CONTRIBUTING.md). Share sensitive findings [privately](https://github.com/wauprianto/IndoDataKit/security/policy). Masking alone does not anonymize data.

IndoDataKit is independent of BPS and Kemendagri. [MIT license for code](https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE) · [Data attribution and source terms](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md)
