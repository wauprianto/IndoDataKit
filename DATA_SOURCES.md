# Data sources / Sumber data

[English](README.md) · [Bahasa Indonesia](README.id.md)

## Administrative names and IDs / Nama dan kode administratif

The original r1 snapshot contained four administrative CSVs that were byte-for-byte copies of the [clean directory at commit 6c3b0fa](https://github.com/prodhokter/dataset-wilayah-indonesia/tree/6c3b0fab94d4600cf33a428753d8df5cbe592b75/clean). The upstream project cites [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) and Kepmendagri No. 300.2.2-2138/2025. Keep the MIT notices for [Ibnul Habib, 2025](licenses/DATASET-WILAYAH.txt) and [Cahya DSN, 2017–2025](licenses/WILAYAH.txt) when redistributing.

Original notices / Lisensi asli · [dataset](https://github.com/prodhokter/dataset-wilayah-indonesia/blob/6c3b0fab94d4600cf33a428753d8df5cbe592b75/LICENSE) · [wilayah](https://github.com/prodhokter/dataset-wilayah-indonesia/blob/6c3b0fab94d4600cf33a428753d8df5cbe592b75/LICENSE-WILAYAH-UPSTREAM.txt)

Snapshot asli r1 berisi empat CSV administratif yang disalin utuh dari versi sumber di atas. Snapshot r2 mempertahankan tiga CSV tanpa perubahan, dan mengoreksi tepat empat nama desa/kelurahan dengan catatan sumber serta alias historis. Angka berikut menunjukkan isi versi 2025 yang disertakan. Nama dan batas administrasi dapat berubah. Sertakan kedua pemberitahuan lisensi MIT saat mendistribusikan ulang data.

| File / Berkas | Rows / Baris | Kemendagri ID | Parent / Induk |
| --- | ---: | ---: | --- |
| [provinces.csv](src/indodatakit/data/provinces.csv) | 38 | 2 | — |
| [regencies.csv](src/indodatakit/data/regencies.csv) | 514 | 4 | province_id |
| [districts.csv](src/indodatakit/data/districts.csv) | 7,285 | 6 | regency_id |
| [villages.csv](src/indodatakit/data/villages.csv) | 83,762 | 10 | district_id |

IDs are strings with separators removed. Retain both the ID and level when joining data. A name may occur more than once within a district. For example, Sorkam Kanan has IDs `1201101001` and `1201102018`.

Simpan kode sebagai teks tanpa titik beserta tingkat wilayahnya. Satu kecamatan bisa memuat dua entri bernama sama, seperti Sorkam Kanan. Gunakan kode sebagai kunci penggabungan.

## BPS ↔ Kemendagri

The [552 pairs](src/indodatakit/data/crosswalk.csv) are a project-maintained reconciliation of numeric identifiers. Provincial IDs follow the [BPS SIRUSA province classification](https://sirusa.bps.go.id/metadata/variabel/b3cc6636-8cf9-9c1c-6be4-d37e22fc02f0). For regencies and cities, the starting point was the [SIRUSA regency/city classification](https://sirusa.bps.go.id/sirusa/variabel/254eccfd-9d13-c7be-d0ef-1643895fa10e). We matched normalized place names, parent provinces and administrative types, reviewed spelling differences and reconciled the Papua subdivisions against BPS [Construction Cost Index 2024](https://www.bps.go.id/id/publication/2024/10/01/a0ce996786e332d81a43d95f/construction-cost-index-province-and-regency-municipality-2024.html). Examples of naming differences include Toba/Toba Samosir and Mahakam Ulu/Mahakam Hulu.

Tim proyek menyusun 552 pasangan kode dari rujukan tersebut. Pencocokan memperhitungkan nama, jenis kabupaten/kota, dan provinsi induk. Klasifikasi kabupaten/kota lama masih memakai pembagian Papua sebelumnya. Kode wilayah hasil pemekaran diselaraskan dengan tabel IKK BPS 2024. Periksa kembali [relasi wilayah BPS](https://sig.bps.go.id/bridging-kode/index) untuk periode penelitian Anda. Pemetaan ini tidak mencakup kode BPS tingkat kecamatan atau desa.

The crosswalk has no official endorsement. Each ID must map uniquely and each mapped parent must agree. Those checks establish internal consistency only. Confirm the vintage of your data with [BPS](https://sig.bps.go.id/bridging-kode/index). BPS domain identifiers used by the API and statistical region codes serve different purposes.

Pemetaan ini dikelola secara independen. Pengujian keunikan dan kesesuaian induk memeriksa konsistensi internal. Kode domain API BPS memiliki fungsi tersendiri dan perlu dicari melalui daftar domain.

## Calendar / Kalender

The [calendar](src/indodatakit/data/holidays.csv) records dates in the published national schedules. Labels are short Indonesian names and project translations. The `leave` category is opt-in. Local holidays, institutional exceptions and subsequent changes are outside this snapshot.

[Kalender](src/indodatakit/data/holidays.csv) mengikuti jadwal nasional yang diterbitkan pemerintah. Nama hari disingkat dan diterjemahkan oleh proyek. Cuti bersama bersifat opsional. Periksa perubahan keputusan, hari libur daerah, dan ketentuan instansi secara terpisah.

- [SKB 2026, Kemenko PMK](https://www2.kemenkopmk.go.id/sites/default/files/pengumuman/2025-09/SKB%20Libur%20Nasional%20dan%20Cuti%20Bersama%20Tahun%202026.pdf) · [Setneg](https://www.setneg.go.id/baca/index/inilah_skb_3_menteri_libur_nasional_dan_cuti_bersama_2026)
- [SKB 2027, Kemenko PMK](https://www2.kemenkopmk.go.id/sites/default/files/pengumuman/2026-09/SKB%20Libur%20Nasional%20dan%20Cuti%20Bersama%20Tahun%202027.pdf) · [Setneg](https://setneg.go.id/baca/index/inilah_skb_3_menteri_libur_nasional_dan_cuti_bersama_2027)

## Examples and API / Contoh dan API

The [sample](src/indodatakit/data/sample.csv) and all test fixtures are synthetic. The [BPS Web API](https://webapi.bps.go.id/documentation/) uses its own access and attribution terms. No API credentials or downloaded statistical series ship with the project. The NIK shape check uses the digit layout described in [PP 40/2019](https://jdih.baliprov.go.id/uploads/produk-hukum/peraturan/2019/PP/pp40-2019bt.pdf). No identity data is queried.

Seluruh data contoh dan pengujian bersifat sintetis. Ketentuan pemakaian dan atribusi data Web API BPS berlaku terpisah. Paket tidak menyertakan kunci API atau seri statistik hasil unduhan. Pemeriksaan pola NIK dilakukan secara lokal tanpa mengakses data kependudukan.

Run `python tools/verify_data.py` to check the bundled files against the recorded digests. Jalankan perintah yang sama untuk memeriksa keutuhan berkas acuan.


## Beta provenance and quality audit / Audit kualitas Beta

Beta 0.2.0b1 retains the 2025 administrative files and all 552 mapping pairs from 0.1.0 unchanged. `indodatakit dataset-info crosswalk` exposes pinned sources and the mixed vintage; `indodatakit audit-regions` checks local digests, unique codes, hierarchy, complete supported mappings and ambiguous names. No official updated boundaries are asserted. See the [reproducible attribution and audit study](docs/releases/0.2.0b1.md).

Beta 0.2.0b1 mempertahankan berkas wilayah tahun 2025 dan seluruh 552 pasangan kode dari versi 0.1.0. Audit hanya memeriksa konsistensi internal. Penggunaan data API tetap mengikuti [ketentuan resmi BPS](https://webapi.bps.go.id/developer/). Kredensial hanya untuk aplikasi terdaftar; penggunaan komersial memerlukan persetujuan BPS sesuai ketentuan. Atribusi yang diwajibkan: “Layanan ini menggunakan API Badan Pusat Statistik (BPS).”

## Beta 0.2.0b3 — snapshot lifecycle / siklus snapshot

This release does not update the seven CSV files or assert newer official data. The bundled regional snapshot is still fixed to the published 2025 reference and the 552 project-maintained mappings. Local manifests and snapshot comparison are tools for review, never an automatic assertion of historical transitions or government certification. Refer to [dataset provenance](docs/dataset-provenance.md).

Rilis ini tidak memperbarui tujuh CSV dan tidak mengklaim data resmi yang lebih baru. Snapshot bawaan masih mengacu pada data wilayah tahun 2025 dan 552 pemetaan proyek. Manifest serta perbandingan snapshot luring membantu peninjauan, bukan klaim otomatis perubahan wilayah atau sertifikasi pemerintah. Lihat [provenance dataset](docs/dataset-provenance.md).


## RC1 — reviewed derived snapshot / snapshot turunan yang ditinjau

The new snapshot `indodatakit-regions-2025-r2` retains all 91,599 administrative codes and all 552 two-level mapping pairs. Only four village labels change, after comparison with Kepmendagri 300.2.2-2138/2025. The [correction ledger](src/indodatakit/data/village_label_corrections.csv) preserves previous labels, revised labels and source PDF pages. Previous labels are lookup aliases; canonical data uses the revised labels. The original r1 village CSV and five-file manifest can be reconstructed and their original digests verified. See [the independent official-source audit and reconstruction instructions](docs/dataset-provenance.md).

Snapshot r2 mempertahankan seluruh kode administratif dan pasangan pemetaan r1. Hanya empat label nama desa/kelurahan yang dikoreksi berdasarkan dokumen resmi 2025; nama lama tetap dapat dicari sebagai alias. Pemeriksaan header BPS 135/2026 memberikan bukti tambahan untuk 552 kode BPS tingkat provinsi/kabupaten/kota, bukan sertifikasi relasi resmi BPS–Kemendagri atau pembaruan otomatis batas wilayah. Ketentuan lisensi dan atribusi sebelumnya tetap berlaku.

## 1.1.0 snapshot review / Pemeriksaan data 1.1.0

The bundled 2025-derived r2 snapshot and crosswalk are unchanged from 1.0.1. Local checks compare recorded digests and internal relationships. The [BPS service check for 1.1.0](https://github.com/wauprianto/IndoDataKit/actions/runs/53109902176) covered a bounded sample of API responses. It cannot establish legal boundaries or refresh these offline tables.

Versi 1.1.0 memakai data wilayah r2 dan pemetaan kode yang sama dengan 1.0.1. Uji Web API BPS tidak memperbarui data luring atau menetapkan batas administrasi terkini. Lihat [asal data dan cakupan pemeriksaan](docs/dataset-provenance.md).
