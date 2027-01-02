# IndoDataKit

<p align="center">
  <a href="https://github.com/sponsors/wauprianto"><img src="docs/assets/readme/sponsor.svg" width="228" alt="Sponsor @wauprianto on GitHub Sponsors"></a>
</p>

<p align="center">
  <img src="docs/assets/readme/banner-id.svg" width="100%" alt="IndoDataKit · Kode BPS 3171 dan Kemendagri 3174 sama-sama menunjuk Jakarta Selatan.">
</p>

<p align="center">
  <strong><a href="README.md">English</a> · <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.id.md">Panduan</a> · <a href="https://pypi.org/project/indodatakit/">PyPI</a> · <a href="https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md">Data</a> · <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.id.md">Riset</a></strong><br>
  <a href="#demo-interaktif">Demo</a> · <a href="#dampak-proyek">Dampak</a> · <a href="#studi-kasus">Studi kasus</a> · <a href="#rencana-pengembangan">Rencana</a> · <a href="#sponsor-proyek">Sponsor</a>
</p>

<p align="center">
  <a href="https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml"><img src="https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main" alt="GitHub Actions · main" height="20"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/releases/tag/v1.1.0"><img src="docs/assets/readme/tag-release.svg" alt="Release v1.1.0" height="20"></a>
  <a href="https://doi.org/10.5281/zenodo.25890532"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25890532.svg" alt="Zenodo DOI 10.5281/zenodo.25890532" height="20"></a>
  <a href="https://pypi.org/project/indodatakit/"><img src="docs/assets/readme/tag-python.svg" alt="Python 3.10+" height="20"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/LICENSE"><img src="docs/assets/readme/tag-license.svg" alt="License MIT" height="20"></a>
</p>

**IndoDataKit** membantu Anda membersihkan rupiah, memeriksa kode wilayah, dan mengaudit CSV secara luring. Fitur inti hanya memakai pustaka standar Python.

## Demo interaktif

> [**Buka demo kode wilayah di Colab**](https://colab.research.google.com/github/wauprianto/IndoDataKit/blob/31a4d8c13b5d65a67a1c0be64c3149697ebdcb44/examples/region-demo.ipynb) atau [unduh notebook dua bahasa](examples/region-demo.ipynb) untuk Jupyter. Jalankan sel secara berurutan. Coba kode BPS `3171`, lalu ganti dengan `3273`.
>
> Pada peta Kemendagri, kode Jakarta Selatan berubah menjadi `3174`, sedangkan kode Kota Bandung tetap `3273`. Contoh ini memakai data publik bawaan tanpa kunci API BPS.

## Dampak proyek

<p align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="docs/assets/readme/metrics-id-mobile.svg">
    <img src="docs/assets/readme/metrics-id.svg" width="100%" alt="91.599 Entri wilayah, 552 Pasangan kode, 18 Aturan pembersihan, 7 Metode StatCore">
  </picture>
</p>

**Penggabungan tabel bisa berhasil meski data masuk ke kota yang salah.** [Audit pemetaan versi 1.1.0](https://github.com/wauprianto/IndoDataKit/blob/v1.1.0/examples/region_join_audit.py) menunjukkan bahwa **174 dari 552** kode BPS bisa salah wilayah jika dicocokkan berdasarkan angka saja. Sebanyak 31 kode lainnya tidak memiliki padanan dengan angka yang sama. Angka ini mengukur potensi kesalahan pada pemetaan provinsi dan kabupaten/kota dalam data acuan turunan 2025. [Periode sumber](docs/dataset-provenance.md) · [Bukti rilis](docs/releases/1.1.0.md)

## Alat dan integrasi

<p align="center">
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/guide.id.md"><img src="docs/assets/readme/tool-py.svg" alt="Python" width="62"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/examples/pandas_survey.py"><img src="docs/assets/readme/tool-grid.svg" alt="pandas" width="62"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/examples/bps_offline.py"><img src="docs/assets/readme/tool-bps.svg" alt="BPS API" width="62"></a>
  <a href="https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.id.md"><img src="docs/assets/readme/tool-sc.svg" alt="StatCore" width="62"></a>
</p>

[**Dukung IndoDataKit**](https://github.com/wauprianto/IndoDataKit/blob/main/docs/support.md#bahasa-indonesia) untuk membantu peninjauan data wilayah dan penulisan panduan dua bahasa. Anda juga bisa [mengirim contoh uji](CONTRIBUTING.md).

## Studi kasus

- **Memetakan hasil survei.** Baris berkode BPS `3171` berasal dari Jakarta Selatan. [Periksa sistem kode](#periksa-data-acuan-wilayah) sebelum menggabungkan tabel dengan peta agar data tidak masuk ke Jakarta Pusat.
- **Memeriksa berkas CSV.** [Contoh survei sintetis](#audit-survei-sebelum-mengekspor-data) memuat tiga sel tidak valid dan satu persentase kosong. Periksa keduanya secara terpisah sebelum mengganti nilai.
- **Membandingkan wilayah.** [Hitung jumlah kecamatan per kabupaten/kota](#analisis-dengan-statcore) dari data publik bawaan. Mediannya **26** di Jawa Barat dan **17** di Jawa Tengah. Hasil ini menggambarkan susunan wilayah pada periode acuan.

[Kandidat SDK JavaScript dan TypeScript](https://github.com/wauprianto/IndoDataKit/tree/main/packages/javascript) dapat dibangun dari kode sumber dan belum terbit di npm.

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

IndoDataKit menyiapkan masukan untuk tujuh metode. [StatCore](https://github.com/wauprianto/StatCore) menjalankan analisis secara terpisah dengan Python 3.11+. [CI rilis 1.1.0](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) menguji StatCore **1.1.2 dan 1.2.0**. [CI integrasi saat ini](https://github.com/wauprianto/IndoDataKit/blob/main/.github/workflows/ci.yml) juga menguji StatCore 1.2.1 yang terbit kemudian. Contoh berikut tetap memakai 1.2.0 agar pengujian rilis awal dapat diulang.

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

## Mengutip IndoDataKit

Untuk versi **1.1.0**, gunakan DOI [10.5281/zenodo.25890532](https://doi.org/10.5281/zenodo.25890532). Jika analisis memakai kode wilayah, cantumkan juga versi data acuan dan periodenya. Lihat [format sitasi](https://github.com/wauprianto/IndoDataKit/blob/main/CITATION.cff), [cara memeriksa arsip](https://github.com/wauprianto/IndoDataKit/blob/main/docs/zenodo.md) dan [sumber data](https://github.com/wauprianto/IndoDataKit/blob/main/DATA_SOURCES.md).

## Rencana pengembangan

[Usulan prioritas](docs/support.md#bahasa-indonesia) berikut masih terbuka untuk ditinjau. Cakupan dan jadwal bergantung pada ketersediaan sumber serta hasil pengujian.

- **Data wilayah.** Bandingkan sumber yang lebih baru dengan [data acuan 2025](docs/dataset-provenance.md). Catat perubahan nama, kode, dan periode agar analisis terdahulu tetap bisa diulang.
- **CSV dan pandas.** Tambahkan pengujian untuk membaca kembali angka desimal hasil ekspor serta membedakan sel tidak valid dari sel kosong.
- **Riset.** Uji versi StatCore lainnya dengan [contoh yang sama](docs/research.id.md) dan dokumentasikan kombinasi yang telah diuji dalam dua bahasa.

## Sponsor proyek

[**Dukung pengelola IndoDataKit melalui GitHub Sponsors**](https://github.com/sponsors/wauprianto) untuk membantu peninjauan data wilayah, pemeliharaan pengujian luring, serta penulisan panduan dua bahasa. Nama atau logo mitra hanya ditampilkan setelah kerja sama terkonfirmasi dan mitra menyetujui pencantumannya.

<!-- Tambahkan tautan dan logo mitra di sini setelah mendapat persetujuan. -->

### Dukung IndoDataKit

Lihat [contoh pekerjaan yang bisa didukung](docs/support.md#bahasa-indonesia) atau [sumbangkan contoh uji sintetis](CONTRIBUTING.md). Sampaikan temuan sensitif melalui [jalur privat](SECURITY.md). Penyamaran sebagian data saja tidak menjamin anonimitas.

IndoDataKit dikembangkan secara independen dari BPS dan Kemendagri. [Lisensi MIT untuk kode](LICENSE) · [Atribusi dan ketentuan sumber data](DATA_SOURCES.md)
