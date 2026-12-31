# Regional snapshot provenance and change management

The package ships a reviewed derivative (r2) of the pinned **2025** administrative snapshot and a project-maintained crosswalk with mixed BPS reference periods. It does **not** represent the latest official administrative boundaries or an officially endorsed BPS–Kemendagri conversion. This module never downloads updates, replaces bundled data, or automatically certifies a source. See [DATA_SOURCES.md](../DATA_SOURCES.md) before redistribution.

## Independent historical BPS-side reconciliation (31 December 2026)

- The 38 provincial code/name combinations agree with the [SIRUSA province classification](https://sirusa.bps.go.id/metadata/variabel/b3cc6636-8cf9-9c1c-6be4-d37e22fc02f0), variable ID 225782, tied to the February 2024 labour-force survey (metadata updated 27 August 2026). Jakarta and Yogyakarta use common abbreviations in that reference.
- The public [SIRUSA regency/city value-domain](https://sirusa.bps.go.id/sirusa/variabel/254eccfd-9d13-c7be-d0ef-1643895fa10e), variable ID 217430 (2024 administrative compilation; metadata updated 11 August 2026), has 514 unique IDs. After case, prefix and punctuation normalization, 484 match the bundled BPS-side code/label combination exactly; four naming variants agree after explicit review. The remaining 26 rows refer to legacy Papua codes.
- [BPS Kabupaten Lingga, IKK 2023](https://linggakab.bps.go.id/id/publication/2023/12/29/3af082297cca1d739a50b730/indeks-kemahalan-konstruksi-kabupaten-lingga-2023.html), national tables printed pp. 66–67 (PDF pp. 77–78), independently confirms all 26 post-subdivision BPS-side codes and names. This reconciles all 514 district/city BPS-side labels across those reference periods. The package also cites [national IKK 2024](https://www.bps.go.id/id/publication/2024/10/01/a0ce996786e332d81a43d95f/construction-cost-index-province-and-regency-municipality-2024.html); its landing-page description confirms the national scope, but its tables were not independently fetched in this review.
- **The BPS-side historical evidence is not a current official crosswalk.** At that historical review stage, the newer official documents had not yet been compared. Neither review certifies an official BPS/Kemendagri relation. Parent relationships and name-based linkage use the pinned administrative data; the project does not silently substitute these values into a different reference year.
- [JDIH BPK's amended Kepmendagri 2025 record](https://peraturan.bpk.go.id/Details/322912/keputusan-mendagri-no-30022-2430-tahun-2025) and [BPS's regional bridging resource](https://sig.bps.go.id/bridging-kode/index) are starting references for the next independently reviewed snapshot. They are not evidence of a completed update.

The fixed historical code/name digest used in tests has SHA-256
`7ac194340edf57483b86eb11b66dfc14a5761dfc4eff5bb52713ca57fa6d3e1a`.
It was constructed independently of bundled records from the visible SIRUSA value domain by applying the following review exceptions and sorting the UTF-8 lines `BPS_CODE:normalized_label\n` (including the final newline). Normalize labels to lowercase; remove a leading administrative prefix `Kota Administrasi`, `Kabupaten Administrasi`, `Kabupaten` or `Kota` followed by whitespace; remove characters outside ASCII a-z and 0-9. Reviewed naming differences at BPS codes 1206 (Toba), 1277 (Padangsidimpuan), 6411 (Mahakam Ulu), 7108 (Kep. Siau Tagulandang Biaro) use the pinned Kemendagri name in the digest. Replace only the following legacy BPS IDs after independently checking the names in the IKK table:

| Old BPS | Historical post-subdivision BPS |
|---|---|
| 9106, 9107, 9108, 9109, 9110, 9171 | 9203, 9202, 9201, 9205, 9204, 9271 |
| 9401, 9402, 9404, 9410, 9411, 9412 | 9501, 9702, 9604, 9605, 9608, 9601 |
| 9413, 9414, 9415, 9416, 9417, 9418 | 9502, 9503, 9504, 9707, 9708, 9704 |
| 9429, 9430, 9431, 9432, 9433, 9434, 9435, 9436 | 9701, 9703, 9705, 9706, 9607, 9602, 9606, 9603 |

These are evidence transformations of historical classification labels, **not** conversion instructions for arbitrary old surveys. The matched-source tests are offline regression fixtures. A future publisher should preserve the fixture and separately review newer evidence rather than overwrite expected hashes until the test passes.

The bundled snapshot has 91,599 region rows and 552 unique two-level crosswalk pairs. Exhaustive lookup regression checks that every row can be found by its code and that name + parent includes the original row: 91,565 unique matches, 34 ambiguous village records, no missing/wrong candidate; ambiguity is not silently resolved. The 16 raw name groups become 17 after the package's punctuation normalization. Of 552 mapping pairs, 205 have different literal codes and 174 would point to a different region if joined on the same literal code across systems.

## Local snapshot format (manifest schema version 1)

Use one separate versioned directory per reviewed source vintage. Include exactly five required CSVs and `manifest.json`. Column order is immaterial, but names must be exactly:

| File | Required fields |
|---|---|
| provinces.csv | id, name |
| regencies.csv | id, province_id, name |
| districts.csv | id, regency_id, name |
| villages.csv | id, district_id, name |
| crosswalk.csv | kemendagri, bps |

Use UTF-8 CSV (optional BOM), text IDs of 2/4/6/10 ASCII digits, nonempty names, unique IDs, and prefix-aligned parent hierarchy. Crosswalk v1 requires complete unique BPS and Kemendagri mappings for provinces and regencies/cities only. BPS codes of regencies must agree with their mapped BPS province prefix. A partial or conflicting crosswalk fails validation; do not invent missing rows.

The exact manifest structure for the bundled reference may be inspected offline:

```python
import json
from indodatakit.reference import snapshot_manifest

print(json.dumps(snapshot_manifest(), ensure_ascii=False, indent=2))
```

The manifest contains `schema_version: 1`, a unique `snapshot` ID, overall `vintage`, and a `datasets` object with five keys (file stem names). Each entry includes `rows`, a reviewed lowercase hex `sha256`, `vintage`, nonempty HTTPS `sources`, and `license_note`. Never put credentials, API keys, token-bearing query strings or other secrets in URLs or metadata. URLs with userinfo and common secret-query parameter names are rejected; this heuristic cannot discover every secret disguised in a path or arbitrary parameter. URLs are never fetched. Use an independently reviewed manifest; the bundled hashes are fixed expected values, not regenerated. For example, safely copy the bundled packaged regional files and its expected manifest into a **new empty directory** to establish a historical baseline (do not overwrite an existing project):

```python
from importlib.resources import files
import json
from pathlib import Path
from indodatakit.reference import snapshot_manifest, validate_snapshot

baseline = Path("regions-2025-baseline")
baseline.mkdir(exist_ok=False)
manifest = snapshot_manifest()
data = files("indodatakit").joinpath("data")
for name in manifest["datasets"]:
    (baseline / f"{name}.csv").write_bytes(data.joinpath(f"{name}.csv").read_bytes())
(baseline / "manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
)
assert validate_snapshot(baseline)["valid"]
```

Malformed manifest objects raise `ValueError`. Inputs must be regular local files, not symlinks. The manifest is limited to 1 MiB; each CSV is limited to 64 MiB and the combined CSVs to 96 MiB. Oversized manifest inputs raise `ValueError`; oversized CSV files report `*.too_large` without parsing. CSV checksum/read/format/schema and structural problems are explicit `issues` and set `valid=False`. Files are read once with bounded reads and the bytes parsed are the bytes hashed. The report verifies integrity and internal consistency against the supplied manifest, **not** the truth, legitimacy or freshness of that manifest's source claims. Review exact primary-source metadata, effective date, redistribution permission and legal decisions before changing a dataset. This is an offline audit of local caller-authorized files only.

## Compare two snapshots without guessing history

```python
from indodatakit.reference import diff_snapshots, validate_snapshot

old = "regions-2025-baseline"
new = "regions-new-reviewed"
assert validate_snapshot(new)["valid"]
report = diff_snapshots(old, new)
for dataset, changes in report["levels"].items():
    print(dataset, {kind: len(rows) for kind, rows in changes.items()})
print(report["crosswalk"])
```

The comparison uses exact codes and reports additions, removals, same-code label changes, BPS mapping additions/removals/changes, and changes to per-file manifest metadata. It does not infer a rename between different codes, split, merge, or historical identity based on a matching name. A validated Kemendagri code encodes its parent prefix, so a change of administrative parent usually implies a changed identifier. A reviewer may explicitly pass a one-to-one transition list, each with `dataset` (one of provinces/regencies/districts/villages), `old_id` (removed code), `new_id` (added code of the same level), and `source` (HTTPS evidence URL). Such transitions report original/new names and parents, identify reparenting, and carry `verified: false`. Additions/removals remain visible; the code does not verify URLs or infer splits/merges. Two different manifests cannot reuse a snapshot ID. Both must pass validation before comparison.

When upgrading, maintain the original snapshot and test digest; independently compare the new source by version/effective date; document unresolved names, disputes, alias decisions and code transitions; validate complete supported crosswalk and run all regression tests; only then publish a new immutable manifest/release. Keep the upstream MIT notices attached to permitted redistributed data and comply with the [BPS terms and attribution](https://webapi.bps.go.id/developer/), including separate requirements for commercial use and source context. Snapshot r2 is a reviewed project-derived correction to the 2025 source, not a newly certified official national snapshot.


## RC1: independent official-document comparison (31 December 2026)

The original r1 is preserved as an independently identifiable vintage. The revision r2 incorporates exactly four label corrections, not boundary or code changes. The original upstream MIT notices are unchanged.

- [Kepmendagri 300.2.2-2138/2025](https://peraturan.bpk.go.id/Details/322942/keputusan-mendagri-no-nomor-30022-2138-tahun): 4,413-page PDF, SHA-256 `ac13b5a57358fcec0503429bb06b2d6b4e5572f65fd0162979b87a79863b1de6`. Comparison of document code columns found exactly 38 provinces, 514 regencies/cities, 7,285 districts and 83,762 villages/urban wards (91,599 codes total), all matching the bundled administrative codes. Of thirteen candidate label differences, nine were explained by formatting or abbreviations and four were visually confirmed and corrected below. The [amendment reference](https://peraturan.bpk.go.id/Details/322912/keputusan-mendagri-no-30022-2430-tahun-2025) is noted separately; this is not certification against all later legal changes.
- BPS decision 135/2026, statistical working areas 2025 semester II ([JDIH BPS](https://jdih.bps.go.id/)): 1,055-page PDF, SHA-256 `4617e27e4cbcab19d5470728d5ad129389fbd288cce7f5fc9bd44643203c475c`. Independently extracted province and regency/city headers match all 38 + 514 BPS-side codes in the two-level crosswalk. 549 normalized labels agree; three reviewed naming variants are BPS code 31 “DKI Jakarta”, 34 “DI Yogyakarta”, and 7108 “Kepulauan Siau Tagulandang Biaro”. No mapping pairs were changed. Normalizing headers using the earlier BPS digest procedure produces SHA-256 `bdd7dde98837906daceb4333dd059e07326178d9157f6855b7b636945300d136`. The review did not establish lower-level BPS/Kemendagri mapping. The BPS statistical-area totals (7,288 districts and 84,292 villages/urban wards) differ by +3 and +530 from the Kemendagri administrative totals; these are **different reference systems**, not missing administrative codes.

| Kemendagri ID | Upstream r1 label | Revised r2 canonical label | Source PDF page |
|---|---|---|---:|
| 1107142046 | Mesjid Gogos | Mesjid Gogo | 120 |
| 6211022005 | Papuyu I Sei Pasaman | Papuyu I Sei. Pasanan | 2645 |
| 7326031004 | Nanggala Sanpiak Satu | Nanggala Sanpiak Salu | 3156 |
| 9504442005 | Leragawi/Megagirakusk | Leragawi/Megagirakuk | 3796 |

The exact ledger is [village_label_corrections.csv](../src/indodatakit/data/village_label_corrections.csv), SHA-256 `ee3bfb6c1cefb0f6ec6b3f292cfdea72acb00d6e88cf053d8bd05f0b1b92184a`. The original village CSV SHA-256 is `d97b37b85fdc9bf065d21df94628787af8ce8381dd831ed15ab168a441f87184`; r2 SHA-256 is `10007e72e61b63e314370c1eb2f15d6b360aa9149a77b6bde84b3daa9911fee1`. All six other original bundled CSVs are unchanged, including the crosswalk, calendar and sample. The ledger is separate from the five-file external manifest schema because its purpose is package alias compatibility, not an extra mandatory snapshot file. Historical aliases resolve to canonical r2 records, respect the parent constraint and preserve ambiguity errors rather than guessing when multiple records match.

The r1 manifest is reconstructed exactly: SHA-256 `40d1cedc3d3406e03fe0846d97e7c40258ab2db2fb0f3efa0aa9264b282898be` using compact JSON with sorted keys, UTF-8, no ASCII escaping and no trailing newline. The package verifies r1 reconstruction against the original village CSV digest. Export both versions for independent comparison:

```python
from pathlib import Path
import json
from indodatakit.reference import (
    HISTORICAL_SNAPSHOT, SNAPSHOT, snapshot_manifest, snapshot_csv_bytes,
    diff_snapshots,
)

for snapshot in (HISTORICAL_SNAPSHOT, SNAPSHOT):
    folder = Path(snapshot)
    folder.mkdir(exist_ok=False)
    manifest = snapshot_manifest(snapshot=snapshot)
    for name in manifest["datasets"]:
        (folder / (name + ".csv")).write_bytes(
            snapshot_csv_bytes(name, snapshot=snapshot)
        )
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

report = diff_snapshots(HISTORICAL_SNAPSHOT, SNAPSHOT)
assert len(report["levels"]["villages"]["renamed"]) == 4
```

The verified diff has exactly four same-code label changes, no added or removed codes and no mapping transitions. Neither snapshot is an officially endorsed current crosswalk. Do not infer historical administrative identity or validate statistical records from the presence of a matching label alone.
