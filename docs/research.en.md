# Local research adapter: IndoDataKit × StatCore

IndoDataKit 1.x prepares **validated numeric input** for the public StatCore Request JSON contract; StatCore 1.1.2 and 1.2.0 (Python 3.11+) independently perform the computations. Install an exact engine version separately (`python -m pip install statcore-labs==1.2.0`). No StatCore import, new core dependency, network call, automatic method selection or inference occurs during preparation. The adapter works on Python 3.10+. This candidate preserves the reviewed seven-method input contract; it does not cover every StatCore method.

## Methods and selection

| Method | Columns | Sample design |
| --- | --- | --- |
| `describe` | 1 | Descriptive summary, at least 1 observation |
| `ci.mean`, `ttest.one` | 1 | Independent observations; at least 2; mean test can specify `--mu` |
| `ttest.welch` | 1 numeric + group column | Two explicitly ordered, distinct group labels; at least 2 observations per group |
| `ttest.paired` | 2 ordered numeric | Within-row pairs; at least 2 complete pairs |
| `pearson`, `spearman` | 2 ordered numeric | Within-row pairs; at least 3 complete pairs |

Never use a statistical test simply because the adapter accepts the shape. Review sampling, measurement units, independence, pairing and method assumptions; inspect the engine result status, warnings and effect sizes. The adapter does not detect sampling bias, duplicates, confounding or statistical degeneracy. Welch A/B direction matches the supplied group labels, and paired A/B follows column order. Values for rows in other groups are rejected rather than silently filtered.

## Replay a local request (synthetic CSV)

Use a UTF-8 CSV with header `amount,group`. For Indonesian decimals that contain commas use a semicolon-delimited file and pass `--delimiter ';'`. Choose `--rules number`, `currency`, or `percent` in column order. For **machine** format, numeric values are already dot-decimal, ungrouped and without units; percentage columns must already be fractions. No locale inference occurs. Unknown categories, malformed headers/rows and invalid numeric cells always raise; only blank selected values may be omitted explicitly with `--missing omit`. Omitting a paired row removes both values, never one independently.

```bash
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output request > request.json
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output manifest > manifest.json
statcore run --input request.json
```

`--output bundle` (default) emits both objects as JSON. `--output request` emits the exact `{"method":...,"params":...}` object accepted by StatCore CLI, API and Studio's request format. Do not upload private observations to third parties. When working with local Python, prepare once so request and manifest come from the same byte snapshot:

```python
from indodatakit.research import prepare_csv
from statcore_labs import run_request
import json
from pathlib import Path

prepared = prepare_csv('study.csv', method='ttest.welch', columns=['amount'],
                       rules={'amount': 'currency'}, input_number_format='indonesian',
                       delimiter=';', group_column='group', group_labels=['A', 'B'])
Path('request.json').write_text(prepared.request_json(), encoding='utf-8')
Path('manifest.json').write_text(prepared.manifest_json(), encoding='utf-8')
result = run_request(json.loads(prepared.request_json()))
assert result['status'] == 'ok'
print(result.summary(locale='en'))
```

Verify `sha256(original bytes)` against `source_sha256`; verify `sha256(UTF-8 canonical request JSON)` against `request_sha256`. Canonical format uses sorted keys, no incidental whitespace, UTF-8, no NaN. The request serializer rejects changed request contents. Preparation records the declared columns/rules, group label selection, locale, delimiter, options and row counts. Retain engine result provenance and exact versions to replay; the source hash does not authenticate origin or establish consent. Avoid editing the shallow dictionaries in a prepared object; hashes are integrity fingerprints, not cryptographic signatures. All artifacts, even selected numeric values, grouping labels and source digests, should be treated as private. Columns not selected are never exported, error messages contain row numbers but not raw values. Redaction is not anonymization.

## Precision and bounds

The adapter parses local numeric strings to Decimal first, converts to float64 only if `Decimal(str(float(value))) == value`, rejects integral values beyond 2^53−1, nonfinite values, magnitudes above 1e100 or nonzero magnitudes below 1e−150. This is a decimal round-trip guard, not exact binary arithmetic. Extreme scales, ties, constant variance and numerical significance still need analysis by the engine. Preparation is bounded to 8 MiB of CSV bytes and 25,000 data rows (a lower limit can be set); it holds a single bounded source snapshot and numeric arrays. It deliberately does not offer unbounded in-memory research extraction.

## Real public reference-data case study

Run from the reviewed checkout with StatCore installed: `python examples/research_region_case.py`. It counts districts per regency/city using the pinned bundled 2025 r2 reference tables, then executes a separate descriptive request for each province. This represents all regencies/cities in the bundled snapshot, so no population inference is claimed. It does not mix BPS and Kemendagri systems. Provenance includes two source manifests plus hashes of each derived CSV and request. The example emits public aggregate structural counts, not personal survey data.

| Region | Regency/city count | Mean districts | Median | Min–max |
| --- | ---: | ---: | ---: | --- |
| Jawa Barat | 27 | 23.2222 | 26 | 3–47 |
| Jawa Tengah | 35 | 16.4571 | 17 | 3–27 |

These counts are based on the reviewed **2025-derived snapshot**, not a claim of current administrative boundaries. See [data sources](../DATA_SOURCES.md). Differences describe reference structure, not a causal or socioeconomic conclusion. The protected 1.0 RC1 BPS live run is historical evidence only, not a live test of the revised BPS client.

## Reproduce an existing research artifact

With the original CSV and a saved private bundle, verify every preparation
field and the canonical request by regenerating them from that source:

```bash
indodatakit research-verify study.csv --bundle bundle.json
indodatakit research-verify study.csv --request request.json --manifest manifest.json
```

The corresponding Python entry points are
`research.verify_csv(source, request_mapping, manifest_mapping)`,
`research.verify_bundle(source, bundle_path)` and
`research.verify_files(source, request_path, manifest_path)`. A match
returns only versions and row counts; inconsistent or malformed artifacts
fail closed. Manifests from 0.3.0b1, 1.0.0rc1, 1.0.0 and 1.0.1 remain supported with their original `statcore_tested_version: 1.1.2`. New 1.1.0 manifests designate 1.2.0 as the newest reviewed engine. The field is preparation compatibility metadata, not a record of which engine actually computed a result. Retain the independent engine result's provenance and installed version; verification does not rerun inference. Sources are
compared byte-for-byte by digest, even for unselected columns.
A coordinated replacement of source, options, request and manifest can
still pass: verification is reproducibility, not a signature or consent.
