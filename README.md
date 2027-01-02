# IndoDataKit

<p align="center">
  <a href="https://github.com/sponsors/wauprianto"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/sponsor.svg" width="228" alt="Sponsor @wauprianto on GitHub Sponsors"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/banner.svg" width="100%" alt="IndoDataKit · BPS 3171 and Kemendagri 3174 both identify South Jakarta.">
</p>

<p align="center">
  <strong><a href="https://github.com/wauprianto/IndoDataKit/blob/main/README.id.md">Bahasa Indonesia</a> · <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md">Guide</a> · <a href="https://pypi.org/project/indodatakit/">PyPI</a> · <a href="https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md">Sources</a> · <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.en.md">Research</a></strong><br>
  <a href="#interactive-demo">Demo</a> · <a href="#project-impact">Impact</a> · <a href="#real-world-use-cases">Use cases</a> · <a href="#development-roadmap">Roadmap</a> · <a href="#sponsor-wall">Sponsors</a>
</p>

<p align="center">
  <a href="https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml"><img src="https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main" alt="GitHub Actions · main" height="20"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/releases/tag/v1.1.0"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tag-release.svg" alt="Release v1.1.0" height="20"></a>
  <a href="https://doi.org/10.5281/zenodo.25890532"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25890532.svg" alt="Zenodo DOI 10.5281/zenodo.25890532" height="20"></a>
  <a href="https://pypi.org/project/indodatakit/"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tag-python.svg" alt="Python 3.10+" height="20"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tag-license.svg" alt="License MIT" height="20"></a>
</p>

**IndoDataKit** cleans Indonesian numbers, checks regional codes and audits CSV files offline. The core uses only the Python standard library.

## Interactive demo

> [**Open the regional code demo in Colab**](https://colab.research.google.com/github/wauprianto/IndoDataKit/blob/31a4d8c13b5d65a67a1c0be64c3149697ebdcb44/examples/region-demo.ipynb) or [download the bilingual notebook](https://github.com/wauprianto/IndoDataKit/blob/31a4d8c13b5d65a67a1c0be64c3149697ebdcb44/examples/region-demo.ipynb) for Jupyter. Run the cells in order. Try BPS `3171` and then `3273`.
>
> The first code needs a different value on a Kemendagri map. South Jakarta becomes `3174`. The second code stays `3273` for Bandung City. The example uses bundled public data and needs no BPS key.

## Project impact

<p align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/metrics-mobile.svg">
    <img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/metrics.svg" width="100%" alt="91,599 Region records, 552 Code pairs, 18 Cleaning rules, 7 StatCore methods">
  </picture>
</p>

**A join can succeed and still put a survey in the wrong city.** In the [1.1.0 join audit](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/region_join_audit.py), **174 of 552** BPS codes would select a different region by digits alone. Another 31 have no same-digit match. These counts measure potential mismatches in the 2025-derived reference, which covers provinces and regencies/cities for this comparison. [Check the source periods](https://github.com/wauprianto/IndoDataKit/blob/main/docs/dataset-provenance.md) · [Release evidence](https://github.com/wauprianto/IndoDataKit/blob/main/docs/releases/1.1.0.md)

## Tools and integrations

<p align="center">
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.en.md"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tool-py.svg" alt="Python" width="62"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/examples/pandas_survey.py"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tool-grid.svg" alt="pandas" width="62"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/examples/bps_offline.py"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tool-bps.svg" alt="BPS API" width="62"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.en.md"><img src="https://raw.githubusercontent.com/wauprianto/IndoDataKit/4e96f1e695164c24899e476c705a5a9b9dfea560/docs/assets/readme/tool-sc.svg" alt="StatCore" width="62"></a>
</p>

[**Support IndoDataKit**](https://github.com/wauprianto/IndoDataKit/blob/main/docs/support.md) to help maintain regional data checks and bilingual guides, or [contribute a test](https://github.com/wauprianto/IndoDataKit/blob/main/CONTRIBUTING.md).

## Real-world use cases

- **Map survey results.** A row labeled BPS `3171` belongs to South Jakarta. [Check the code system](#check-the-regional-reference) before joining it to a map, or it could land in Central Jakarta.
- **Review a CSV export.** The [synthetic survey](#audit-a-survey-before-exporting-it) has three invalid cells and one missing percentage. Review them separately before replacing any values.
- **Compare regions.** [Count districts per regency or city](#work-with-statcore) in the public reference. The median is **26** in West Java and **17** in Central Java. This describes the administrative units in the snapshot.

The [JavaScript and TypeScript candidate](https://github.com/wauprianto/IndoDataKit/tree/main/packages/javascript) can be built from source. It has not been published to npm.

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

IndoDataKit prepares seven request types. [StatCore](https://github.com/wauprianto/StatCore) performs the analysis separately on Python 3.11+. The [1.1.0 CI run](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) tested StatCore **1.1.2 and 1.2.0**. [Current integration CI](https://github.com/wauprianto/IndoDataKit/blob/main/.github/workflows/ci.yml) also checks StatCore 1.2.1, released later. The example keeps 1.2.0 for reproducing the original release.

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

## Cite IndoDataKit

If you used **1.1.0**, cite [the archived release](https://doi.org/10.5281/zenodo.25890532). For regional analyses, identify the regional snapshot and reference period too. See [citation metadata](https://github.com/wauprianto/IndoDataKit/blob/main/CITATION.cff), [archive verification](https://github.com/wauprianto/IndoDataKit/blob/main/docs/zenodo.md) and [data sources](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md).

## Development roadmap

These [maintenance priorities](https://github.com/wauprianto/IndoDataKit/blob/main/docs/support.md) are open for review. Scope and timing depend on source availability and testing.

- **Regional data.** Compare newer sources with the [2025 snapshot](https://github.com/wauprianto/IndoDataKit/blob/main/docs/dataset-provenance.md). Record changes in names, codes and reference periods so older analyses can still be reproduced.
- **CSV and pandas.** Add cases that read exported decimals back in and distinguish invalid cells from missing values.
- **Research.** Check additional StatCore versions against the [same examples](https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.en.md) and document the tested combinations in both languages.

## Sponsor wall

[**Sponsor IndoDataKit’s maintainer**](https://github.com/sponsors/wauprianto) to help review regional data changes, maintain offline tests and write bilingual guides. We publish a partner’s name or logo here only after the partnership is confirmed and the partner approves public recognition.

<!-- Add confirmed, approved sponsor links and logos here. -->

### Support IndoDataKit

[See examples of the work](https://github.com/wauprianto/IndoDataKit/blob/main/docs/support.md) or [contribute a synthetic test case](https://github.com/wauprianto/IndoDataKit/blob/main/CONTRIBUTING.md). Share sensitive findings [privately](https://github.com/wauprianto/IndoDataKit/security/policy). Masking alone does not anonymize data.

IndoDataKit is independent of BPS and Kemendagri. [MIT license for code](https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE) · [Data attribution and source terms](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md)
