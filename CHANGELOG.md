# Changelog / Catatan perubahan

## 1.1.0 — Research and BPS reliability (2027-01-01)

[PyPI](https://pypi.org/project/indodatakit/1.1.0/) · [GitHub release](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.1.0) · [Publication run](https://github.com/wauprianto/IndoDataKit/actions/runs/53115869482)

- Independently test StatCore 1.1.2 and 1.2.0 against the same seven research methods; keep all historical manifest fields verifiable.
- Warn on decimal round-trip loss in BPS float mode, including underflow, while preserving raw JSON types; record a loss count in retrieval metadata.
- Add an optional soft request time budget across retries and response reads; hard external timeouts remain necessary.
- Preserve the bundled historical 2025-derived reference and crosswalk bytes. No freshness certification is implied.

Rilis ini menambah cakupan uji integrasi riset, peringatan presisi desimal, dan batas waktu lunak untuk permintaan BPS. Data acuan wilayah tetap sama.

[Release notes / Catatan rilis](docs/releases/1.1.0.md)

## 1.0.1 — Documentation, metadata and replay compatibility

- Refresh bilingual README, package summary, discoverability keywords, exact-version links, release integrity and privacy guidance.
- Remove outdated pre-publication wording now that 1.0.0 has been published and verified.
- Preserve the stable engine, API/CLI contract, reference data, BPS client and runtime dependencies. Explicitly retain verification of manifests created with 1.0.0 when moving to the new patch version.

Pembaruan dokumentasi dan metadata, serta kompatibilitas verifikasi manifest 1.0.0. Tidak ada perubahan algoritme, data acuan, klien BPS, atau dependensi.

[Release notes / Catatan rilis](docs/releases/1.0.1.md)

## 1.0.0 — First major stable release

- Promote the reviewed 1.0 RC1 implementation without changes to cleaning, BPS, datasets, research algorithms or dependencies.
- Freeze the stable public API/CLI compatibility contract and retain replay compatibility with Beta and RC1 artifacts.
- Finalize bilingual documentation, stable package metadata and exact-version publication guidance. Previous published releases remain immutable.

Rilis mayor stabil pertama mempertahankan implementasi RC1, kontrak kompatibilitas, serta verifikasi manifest lama. Versi 1.0.0 telah diterbitkan melalui Trusted Publishing pada 1 Januari 2027 setelah persetujuan pemilik dan validasi artefak final.

[Release notes / Catatan rilis](docs/releases/1.0.0.md)

## 1.0.0rc1 — Compatibility and replay verification

- Freeze the reviewed callable, cleaning-rule and CLI argument compatibility surface from 0.2.0 and 0.3.0b1.
- Add local research verification from bundle or separate request/manifest, including replay against original CSV bytes and all preparation options.
- Preserve the existing cleaner, dataset and BPS client; retain the versioned source and offline validation boundaries.
- Release candidate only; final 1.0.0 requires a separate acceptance review.

[Release notes / Catatan rilis](docs/releases/1.0.0rc1.md)

## 0.3.0b1 — Research Integration Beta

- Add an offline bounded CSV-to-StatCore Request JSON adapter for seven methods, explicit selected columns, numeric locale, complete-case policy, and deterministic private source/request manifests.
- Add CLI, bilingual guides, public regional descriptive case study, optional pinned StatCore/SciPy integration tests, and synthetic performance benchmark.
- Keep the 0.2.0 Stable cleaning API, reference bytes and core dependency-free behavior unchanged.

Kandidat prarilis integrasi penelitian; belum rilis stabil.

[Release notes / Catatan rilis](docs/releases/0.3.0b1.md)

## 0.2.0 — First stable release

- Promote the reviewed RC1 implementation and r2 snapshot without algorithm, dependency or data changes.
- Finalize version metadata, bilingual installation and migration guidance, and stable release checks.
- Retain the RC1 GitHub pre-release, Beta 3 on PyPI, and earlier immutable versions. RC1 was not uploaded to PyPI.

Versi stabil pertama mempertahankan implementasi dan snapshot RC1. Metadata, dokumentasi serta pemeriksaan rilis diselaraskan. Versi lama tidak ditimpa.

[Release notes / Catatan rilis](docs/releases/0.2.0.md)

## 0.2.0rc1 — Release candidate (pre-release)

- Reconcile all 91,599 administrative identifiers and 552 upper-level BPS identifiers with independently reviewed primary documents.
- Correct four village labels in a separately identified derived snapshot; preserve historical spellings for lookup, original evidence and attribution.
- Expand protected, bounded BPS live verification; retain separate evidence for offline tests, the previous Beta live smoke and the RC live run.
- Add release-candidate distribution/tag verification and update bilingual documentation.

Kandidat RC memperbarui empat label desa, mempertahankan alias historis, memperkuat provenance dan prosedur pengujian BPS. Bukan rilis stabil. Versi sebelumnya tetap utuh.

[Release notes / Catatan rilis](docs/releases/0.2.0rc1.md)

## 0.2.0b3 — [Reliability hardening Beta](https://pypi.org/project/indodatakit/0.2.0b3/)

- Preserve valid nullable pandas scalar values and distinguish invalid cells from missing values.
- Add explicit numeric interchange formats, fail-closed invalid-cell limits, and privacy-conscious CSV export options.
- Add optional precision/provenance and guarded pagination for the BPS client.
- Add offline snapshot manifests, validation and comparison; bundled reference CSVs remain unchanged.
- Extend quality gates, regression/property tests, performance benchmarks and release artifacts.

Memperkuat integritas pandas dan CSV, privasi, klien BPS, provenance snapshot, serta pengujian. Data acuan bawaan tidak diubah. Ini prarilis, bukan klaim stable atau pembaruan data resmi.

[Release notes / Catatan rilis](docs/releases/0.2.0b3.md)

## 0.2.0b2 — [Beta](https://pypi.org/project/indodatakit/0.2.0b2/)

- Refresh the PyPI description, explicit Beta installation examples and version-pinned documentation links.
- Improve package summary, discoverability, Python compatibility classifiers and project links.
- Preserve all Beta 0.2.0b1 cleaning methods, BPS client behavior, dependencies and reference datasets; this remains a pre-release.

Deskripsi PyPI, petunjuk instalasi Beta, dan tautan dokumentasi diperbarui. Mesin pembersihan, klien BPS, dependensi, dan data acuan tetap sama. Versi ini tetap prarilis.

[Release notes / Catatan rilis](docs/releases/0.2.0b2.md)

## 0.2.0b1 — [Beta](https://pypi.org/project/indodatakit/0.2.0b1/) · 2026-12-31 (WIB)

- Pinned snapshot metadata, offline regional hierarchy and crosswalk audits, ambiguity counts, and an actual reference-code join case study.
- Opt-in bounded BPS retries, Retry-After budget, safe status metadata, strict JSON parsing and streaming observation decoding.
- Cached region child lookups, synthetic CSV benchmark and bilingual usage guidance.
- Published the wheel and sdist on PyPI. The bundled reference CSVs are unchanged. Alpha 0.1.0 remains available.

Wheel dan arsip sumber (sdist) Beta telah terbit di PyPI. Berkas CSV acuan tetap sama dan Alpha 0.1.0 tetap tersedia.

[Release notes / Catatan rilis](docs/releases/0.2.0b1.md)

## 0.1.0

[Release notes / Catatan rilis](docs/releases/0.1.0.md)

### English

- Initial Python package and command line interface with 17 shared rules, CSV audits and optional pandas support.
- Offline Indonesian region lookup down to village level, with a province and regency/city BPS crosswalk.
- National calendars for 2026 and 2027, address and contact processing, display masks, coordinates and an optional BPS client.
- Pre-release hardening: strict BPS catalog pagination and period-page forwarding, supported calendar interval validation, and opt-in spreadsheet-safe CSV text export.
- Bilingual examples and data provenance. See [data coverage](DATA_SOURCES.md) for version limits.

### Bahasa Indonesia

- Paket Python dan CLI perdana dengan 17 aturan bersama, audit CSV, serta dukungan pandas opsional.
- Pencarian wilayah luring hingga desa/kelurahan dengan pemetaan kode BPS untuk provinsi serta kabupaten/kota.
- Kalender nasional 2026 dan 2027, pengolahan alamat dan kontak, penyamaran, koordinat, serta klien BPS opsional.
- Penguatan prarilis: validasi ketat pagination katalog BPS dan halaman periode, validasi interval kalender, serta opsi ekspor teks CSV aman-spreadsheet.
- Contoh dan catatan sumber dalam dua bahasa. Baca [cakupan data](DATA_SOURCES.md) untuk batasan versi.
