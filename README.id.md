# IndoDataKit

**Bersihkan angka Indonesia, periksa kode wilayah, dan audit CSV secara luring dengan Python.**

[![PyPI](https://img.shields.io/pypi/v/indodatakit)](https://pypi.org/project/indodatakit/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)](https://pypi.org/project/indodatakit/1.1.0/)
[![Pengujian cabang utama](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![MIT](https://img.shields.io/badge/lisensi-MIT-16826c)](LICENSE)
[![Dukung Prian](https://img.shields.io/badge/Sponsor-%40wauprianto-bf3989)](https://github.com/sponsors/wauprianto)

[**English**](README.md) · [Python, CLI, dan pandas](docs/guide.id.md) · [Sumber data](DATA_SOURCES.md) · [Dukung proyek ini](docs/support.md#bahasa-indonesia)

**Wilayah mana yang dimaksud dengan `3171`?** Dalam data acuan paket ini, kode tersebut berarti Jakarta Selatan di sistem BPS dan Jakarta Pusat di sistem Kemendagri. Menggabungkan tabel berdasarkan kesamaan angka bisa membuat data masuk ke kota yang salah tanpa memunculkan pesan galat. IndoDataKit membantu Anda memeriksa sistem kode sebelum menggabungkan tabel.

Anda juga bisa mengolah rupiah, tanggal, dan persentase, menemukan sel bermasalah, serta menyiapkan data analisis yang dapat diperiksa ulang. Fitur inti hanya memakai pustaka standar Python. Akses internet diperlukan saat Anda memanggil klien Web API BPS.

## Instalasi 1.1.0

[PyPI](https://pypi.org/project/indodatakit/1.1.0/) · [Rilis GitHub](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.1.0) · [Catatan rilis dan pengujian](docs/releases/1.1.0.md)

Gunakan Python 3.10+ dalam lingkungan virtual. Untuk DataFrame, gunakan `python -m pip install "indodatakit[pandas]==1.1.0"` pada langkah instalasi.

```bash
python -m pip install "indodatakit==1.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Hasilnya menampilkan `indodatakit 1.1.0` dan Jakarta Selatan dengan kode Kemendagri `3174`. Rilis ini menambahkan peringatan kehilangan presisi desimal dalam mode float BPS dan opsi batas waktu lunak untuk permintaan. Data acuan wilayah tetap bersumber dari 2025.

## Coba aturan pembersihan secara luring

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

Simpan kode sebagai teks agar nol di awal tetap ada. Periksa pilihan wilayah sebelum menetapkan kode. Misalnya, `clean.regency("Bandung")` memunculkan `AmbiguousRegionError` karena Kota Bandung dan Kabupaten Bandung adalah dua wilayah berbeda.

## Periksa data acuan wilayah

```bash
python -m indodatakit dataset-info crosswalk
python -m indodatakit audit-regions
```

| Pemeriksaan pada `indodatakit-regions-2025-r2` | Hasil |
| --- | ---: |
| Entri wilayah di empat tingkat administrasi | 91.599 |
| Pasangan kode BPS ↔ Kemendagri untuk provinsi dan kabupaten/kota | 552 |
| Pasangan dengan angka kode berbeda | 205 |
| Dari pasangan tersebut, kode yang akan salah wilayah jika dicocokkan berdasarkan angka | 174 |
| Pemetaan yang hilang pada dua tingkat yang didukung | 0 |

Sebanyak 91.599 entri mencakup 38 provinsi, 514 kabupaten/kota, 7.285 kecamatan, dan 83.762 desa/kelurahan. **Pemetaan ke kode BPS belum mencakup kecamatan dan desa.** Audit memeriksa konsistensi internal. Tinjau [periode sumber dan koreksi nama](docs/dataset-provenance.md) sebelum memakai data ini untuk tahun laporan tertentu.

## Audit survei sebelum mengekspor data

Gunakan [skrip contoh](examples) dan [CSV sintetis](src/indodatakit/data/sample.csv). Ambil tag dengan perintah berikut atau [unduh ZIP](https://github.com/wauprianto/IndoDataKit/archive/refs/tags/v1.1.0.zip), ekstrak, lalu jalankan skrip dari folder yang memuat `pyproject.toml`.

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

**Kode keluar 1 sesuai dengan contoh.** Baris data keempat memuat tiga sel bermasalah berupa tanggal yang tidak ada, wilayah ambigu, dan nominal yang tidak dapat dibaca sebagai angka. Persentase kosong pada baris ketiga dihitung terpisah. Periksa laporan sebelum memutuskan apakah sel perlu dikoreksi, ditolak, atau dikosongkan.

```bash
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

Gunakan nama berkas keluaran baru. Perintah ini mengosongkan sel yang hilang atau bermasalah. Tambahkan `--max-invalid 0` untuk membatalkan ekspor jika ada sel yang tidak valid. Angka keluaran memakai titik desimal secara bawaan. Saat membacanya kembali, pilih `--input-number-format machine` dan terapkan hanya aturan yang masih sesuai dengan isi kolom.

## Analisis dengan StatCore

IndoDataKit menyiapkan masukan untuk tujuh metode. [StatCore](https://github.com/wauprianto/StatCore) menjalankan analisis secara terpisah dengan Python 3.11+. [CI rilis 1.1.0](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) menguji StatCore **1.1.2 dan 1.2.0**. StatCore 1.2.1 terbit sesudahnya dan berada di luar cakupan pengujian rilis ini. Contoh berikut memakai 1.2.0 agar Anda dapat mengulang kombinasi yang sudah diuji.

Dari folder yang sama, hitung jumlah kecamatan per kabupaten/kota berdasarkan data acuan publik yang disertakan.

```bash
python -m pip install "statcore-labs==1.2.0"
python examples/research_region_case.py
```

Dalam data ini, Jawa Barat memiliki 27 kabupaten/kota dengan median 26 kecamatan. Jawa Tengah memiliki 35 kabupaten/kota dengan median 17 kecamatan. Angka ini menggambarkan struktur administrasi. Untuk CSV sendiri, ikuti [contoh uji Welch dan verifikasi](docs/research.id.md). Simpan berkas masukan secara privat karena memuat observasi individual. Periksa juga asumsi penelitian.

## Panduan dan bukti pengujian

| Kebutuhan | Rujukan |
| --- | --- |
| Memilih di antara 18 aturan pembersihan, mengaudit CSV, atau memakai pandas | [Panduan](docs/guide.id.md) · [Contoh DataFrame](examples/pandas_survey.py) |
| Membaca WIB/WITA/WIT, memeriksa kalender 2026–2027, atau menyamarkan kontak | [Tanggal, alamat, dan validasi](docs/guide.id.md) · [Batas perlindungan privasi](SECURITY.md) |
| Mengambil data BPS dengan kunci sendiri | [Klien BPS dan atribusi](docs/guide.id.md#5-web-api-bps) · [Contoh luring](examples/bps_offline.py) |
| Meninjau pembaruan | [Kompatibilitas](docs/compatibility.md) · [Catatan perubahan](CHANGELOG.md) · [Publikasi PyPI](https://github.com/wauprianto/IndoDataKit/actions/runs/53115869482) |

[Uji BPS terlindungi pada 1 Januari 2027](https://github.com/wauprianto/IndoDataKit/actions/runs/53109902176) memeriksa 34 ID domain, 10 ID periode, dan 70 observasi numerik pada commit 1.1.0. Hasil tersebut berlaku untuk satu kali pengujian. Isi katalog, kuota, dan ketersediaan layanan dapat berubah.

## Dukung IndoDataKit

[**Jadilah sponsor Prian di GitHub**](https://github.com/sponsors/wauprianto) untuk membantu peninjauan perubahan kode wilayah, pemeliharaan pengujian luring, serta penulisan panduan praktis dalam bahasa Indonesia dan Inggris. Lihat [contoh pekerjaan yang bisa didukung](docs/support.md#bahasa-indonesia) atau [sumbangkan contoh uji sintetis](CONTRIBUTING.md). Sampaikan temuan sensitif melalui [jalur privat](SECURITY.md). Penyamaran sebagian data saja tidak menjamin anonimitas.

IndoDataKit dikembangkan secara independen dari BPS dan Kemendagri. [Lisensi MIT untuk kode](LICENSE) · [Atribusi dan ketentuan sumber data](DATA_SOURCES.md)
