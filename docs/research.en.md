# Local research adapter: IndoDataKit × StatCore

IndoDataKit 1.1.0 prepares numeric inputs for seven StatCore methods offline on Python 3.10+. Preparation does not require StatCore or select a method. To run the analysis, use a separate Python 3.11+ environment with `python -m pip install "indodatakit==1.1.0" "statcore-labs==1.2.0"`.

[Release CI](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) tested StatCore 1.1.2 and 1.2.0 separately. [Current CI](../.github/workflows/ci.yml) checks 1.2.1 and 1.2.3 after release and verifies that each request can be replayed from its original CSV and manifest. The [integration test](../tests/test_v03_research.py) checks all seven request types, including both endpoints of the 95% mean interval against SciPy. Keep the 1.1.0 manifest field `statcore_tested_version` at `1.2.0`. Read `provenance.sdk` in each result for the engine that actually ran.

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

Save these synthetic values as UTF-8 `study.csv` in an empty directory. The semicolon separates fields so the decimal comma stays inside the amount.

```csv
amount;group
Rp81,00;A
Rp85,00;A
Rp90,00;A
Rp87,00;A
Rp92,00;A
Rp76,00;B
Rp79,00;B
Rp83,00;B
Rp80,00;B
Rp85,00;B
```

Choose `number`, `currency` or `percent` rules in column order. Machine format expects dot decimals without grouping or units and percentages as fractions. Invalid numbers, unknown labels and malformed rows raise errors. Only blank selected values can be omitted with `--missing omit`. Omission removes whole pairs for paired methods.

```bash
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output request > request.json
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output manifest > manifest.json
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output bundle > bundle.json
indodatakit research-verify study.csv --bundle bundle.json
statcore run --input request.json
```

Compare with [StatCore’s Welch example](https://github.com/wauprianto/StatCore/blob/main/docs/community.md). The mean difference A − B is Rp6.40, with a 95% confidence interval of approximately Rp0.636 to Rp12.164 and two-sided p ≈ 0.03377. The units come from the source CSV. Keep them with your report.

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

Run from the reviewed checkout with StatCore installed: `python examples/research_region_case.py`. It counts districts per regency/city using the pinned bundled 2025 r2 reference tables, then executes separate descriptive requests for West Java and Central Java. This represents all regencies/cities in the bundled snapshot, so no population inference is claimed. It does not mix BPS and Kemendagri systems. Provenance includes two source manifests plus hashes of each derived CSV and request. The example emits public aggregate structural counts, not personal survey data.

| Region | Regency/city count | Mean districts | Median | Min–max |
| --- | ---: | ---: | ---: | --- |
| Jawa Barat | 27 | 23.2222 | 26 | 3–47 |
| Jawa Tengah | 35 | 16.4571 | 17 | 3–27 |

These counts are based on the reviewed **2025-derived snapshot**, not a claim of current administrative boundaries. See [data sources](../DATA_SOURCES.md). Differences describe reference structure, not a causal or socioeconomic conclusion. This case study runs offline. The [1.1.0 BPS service check](releases/1.1.0.md) was separate.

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
