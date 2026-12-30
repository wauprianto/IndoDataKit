# Changelog / Catatan perubahan

## 0.2.0b1 — Beta candidate / Kandidat Beta

- Pinned snapshot metadata, offline regional hierarchy and crosswalk audits, ambiguity counts, and an actual reference-code join case study.
- Opt-in bounded BPS retries, Retry-After budget, safe status metadata, strict JSON parsing and streaming observation decoding.
- Cached region child lookups, synthetic CSV benchmark and bilingual usage guidance.
- Versioned beta packaging; no changes to bundled reference CSVs or previously published 0.1.0.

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
