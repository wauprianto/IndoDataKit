# IndoDataKit

**Data Indonesia yang bersih dan siap untuk penelitian.**

**Bahasa Indonesia** · [English](README.md) · [Panduan](docs/guide.id.md) · [Sumber data](DATA_SOURCES.md) · [Kontribusi](CONTRIBUTING.md)

[![Pengujian cabang utama](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![PyPI releases](https://img.shields.io/pypi/v/indodatakit)](https://pypi.org/project/indodatakit/#history)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)
[![MIT](https://img.shields.io/badge/lisensi-MIT-16826c)](LICENSE)

IndoDataKit adalah toolkit Python sumber terbuka dan independen untuk membersihkan, memvalidasi, serta menggabungkan data Indonesia melalui alur kerja yang dapat direproduksi. Olah survei, transaksi, CSV atau DataFrame pandas, konversi kode wilayah BPS ↔ Kemendagri, dan siapkan masukan penelitian untuk [StatCore](https://github.com/wauprianto/StatCore). Fitur inti berjalan luring tanpa dependensi pihak ketiga; hanya klien opsional Web API BPS yang dipanggil secara eksplisit menggunakan jaringan.

**91.599 entri wilayah · 552 pasangan kode BPS tingkat atas · 18 aturan pembersihan · 7 metode permintaan penelitian**

[Paket PyPI](https://pypi.org/project/indodatakit/) · [Rilis GitHub](https://github.com/wauprianto/IndoDataKit/releases) · [Kebijakan kompatibilitas](docs/compatibility.md) · [Laporkan masalah keamanan](https://github.com/wauprianto/IndoDataKit/security/policy)

## Mulai cepat

```python
from indodatakit import clean

clean.currency("Rp1.250.000,50")   # Decimal('1250000.50')
clean.date("17 Agustus 2026")      # '2026-08-17'
clean.phone("0812-3456-7890")      # '+6281234567890'
clean.province("Jabar")            # 'Jawa Barat'
clean.bps_to_kemendagri("3171")    # '3174'
```

## Instalasi

[IndoDataKit 1.0.0 Stable](https://pypi.org/project/indodatakit/1.0.0/) menetapkan kontrak API/CLI mayor stabil pertama. Kandidat 1.1.0 mempertahankan mesin pembersihan dan data acuan, menambahkan interoperabilitas StatCore 1.2.0 dan 1.1.2, verifikasi artefak historis, peringatan presisi BPS, serta anggaran waktu lunak opsional. Publikasi memerlukan validasi rilis baru. Untuk versi stabil terbaru yang sudah terbit, jalankan `python -m pip install --upgrade indodatakit`. Untuk mereproduksi contoh rilis ini, gunakan versi tepat di bawah. Rilis sebelumnya tetap tersedia.

```bash
python -m pip install "indodatakit==1.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Hasilnya menampilkan `indodatakit 1.1.0` dan data Jakarta Selatan dengan kode Kemendagri `3174`. Fitur inti hanya membutuhkan pustaka standar Python. Untuk DataFrame, jalankan `python -m pip install "indodatakit[pandas]==1.1.0"`.

Python 3.10+ didukung; CI rilis saat ini menguji 3.10, 3.12, 3.13 dan 3.14; integrasi StatCore opsional memerlukan Python 3.11+. Lihat [riwayat rilis](https://pypi.org/project/indodatakit/#history) untuk menginstal versi lama secara eksplisit.

## Fitur IndoDataKit

| Fitur | Cakupan 1.0 |
| --- | --- |
| Angka lokal | Desimal presisi, rupiah, persen, singkatan besaran, dan format tampilan |
| Tanggal | Format hari-bulan-tahun, nama bulan, WIB/WITA/WIT, libur nasional 2026–2027 dan opsi cuti bersama |
| Wilayah | 38 provinsi, 514 kabupaten/kota, 7.285 kecamatan, dan 83.762 desa/kelurahan |
| Penggabungan data | Konversi BPS ↔ Kemendagri untuk provinsi serta kabupaten/kota, pemeriksaan nama ambigu, dan audit pemetaan |
| Teks dan kontak | Komponen alamat, RT/RW, nomor telepon, jawaban ya/tidak, validasi format, dan penyamaran sebagian data |
| Tabel | Kumpulan baris, CSV yang diproses bertahap, pandas, dan CLI dengan 18 aturan pembersihan |
| Statistik publik | Domain BPS, variabel, periode, tabel dinamis, opsi percobaan ulang terbatas, dan penguraian observasi secara bertahap |
| Koordinat | Jarak lintasan lingkaran besar dan pemeriksaan awal cakupan geografis |
| Penelitian reproducible | Tujuh bentuk request StatCore, pemilihan kolom, manifest checksum, dan verifikasi ulang lokal |

## Audit kode wilayah sebelum menggabungkan data

Setelah menginstal paket yang sesuai, jalankan kedua perintah ini secara luring.

```bash
python -m indodatakit dataset-info crosswalk
python -m indodatakit audit-regions
```

Perintah pertama menampilkan sumber dan checksum untuk 552 pasangan kode BPS ↔ Kemendagri (khusus provinsi dan kabupaten/kota). Perintah kedua memeriksa 91.599 entri wilayah, kode induk, dan seluruh 552 pasangan. Untuk snapshot turunan 2025 yang ditinjau, hasilnya mencakup `"valid": true` dan `"missing_mappings": 0`. Sebanyak 91.599 kode administratif dan 552 kode BPS tingkat atas sesuai dengan dokumen primer yang diperiksa secara independen. Empat nama desa dikoreksi dengan alias historis. Audit runtime hanya memeriksa konsistensi internal, bukan status hukum atau batas terkini.

[Uji BPS live 1.0 RC1 yang terlindungi](https://github.com/wauprianto/IndoDataKit/actions/runs/53092057407) memvalidasi 34 ID domain, 10 ID periode dan 70 observasi numerik dalam mode Decimal, termasuk provenance tanpa kredensial. Bukti historis ini berlaku untuk klien BPS seri 1.0 yang tidak diubah, bukan pemantauan berkelanjutan atau pengujian seluruh tabel BPS. Jumlahnya dapat berubah. Baca [ketentuan BPS](https://webapi.bps.go.id/developer/) dan gunakan kunci API aplikasi terdaftar sendiri.

## Jalankan contoh untuk rilis ini

Skrip dan skema contoh memerlukan berkas sumber yang sesuai. Untuk rilis ini, ambil tag melalui Git atau [unduh ZIP](https://github.com/wauprianto/IndoDataKit/archive/refs/tags/v1.1.0.zip). Jika memakai ZIP, ekstrak lalu mulai dari `python examples/clean_survey.py` di folder yang memuat `pyproject.toml`.

```bash
git clone --branch v1.1.0 --depth 1 https://github.com/wauprianto/IndoDataKit.git
cd IndoDataKit
python examples/clean_survey.py
python examples/region_join_audit.py
python examples/bps_offline.py
python tools/benchmark.py --rows 10000 100000
```

Untuk instalasi dari kode sumber, jalankan `python -m pip install .` atau `python -m pip install ".[pandas]"` di folder sumber versi ini. Di Windows, Anda bisa menggunakan `py` sebagai pengganti `python`.

Studi penggabungan menemukan 205 pasangan dengan kode berbeda. Dalam 174 kasus, mencocokkan angka kode secara langsung akan menghasilkan wilayah yang salah. Contoh BPS menggunakan data sintetis dan tidak memerlukan kunci API.

## Integrasi penelitian dengan StatCore

Siapkan permintaan lokal transparan untuk tujuh metode statistik, dengan format angka, pemilihan kolom, kebijakan kasus lengkap dan manifest checksum sumber/permintaan eksplisit. StatCore adalah mesin opsional terpisah (Python 3.11+); penyiapan tidak membutuhkan dependensi inti baru atau jaringan. Permintaan memuat observasi numerik per individu; simpan privat. Adapter tidak memilih metode otomatis atau menjamin asumsi terpenuhi.

```bash
indodatakit research survey.csv --method describe --columns amount --rules currency --input-number-format indonesian --output request > request.json
statcore run --input request.json
```

Instal `statcore-labs==1.2.0` secara terpisah sebelum menjalankan analisis (1.1.2 juga ditinjau; pertahankan versi mesin yang tepat untuk reproduksibilitas). Baca [panduan penelitian](docs/research.id.md) untuk verifikasi manifest, batasan dan studi kasus wilayah publik.

Verifikasi bundel riset terhadap sumber lokal sebelum menjalankan ulang analisis. Pemeriksaan mereproduksi request dan manifest, bukan membuktikan asal atau validitas statistik.

```bash
indodatakit research survey.csv --method describe --columns amount --rules currency --input-number-format indonesian --output bundle > research.json
indodatakit research-verify survey.csv --bundle research.json
```

Lihat [kebijakan kompatibilitas](docs/compatibility.md).

## Hindari kekeliruan saat menggabungkan data

Dalam tabel yang disertakan, `3171` merujuk ke Jakarta Selatan pada sistem BPS dan Jakarta Pusat pada sistem Kemendagri. Tentukan sistem saat mencari kode. Jika sebuah nama merujuk ke beberapa wilayah, periksa seluruh kandidat.

```python
from indodatakit.region import by_code, search

place = by_code("3171", system="bps")
print(place.name, place.kemendagri)  # Kota Administrasi Jakarta Selatan 3174

for item in search("Bandung", level="regency"):
    print(item.name, item.bps)
# Kabupaten Bandung 3204
# Kota Bandung 3273
```

`clean.regency("Bandung")` memunculkan `AmbiguousRegionError`. Gunakan `"Kota Bandung"` atau `"Kab. Bandung"` setelah memeriksa dokumen asal.

## Coba audit CSV

Jalankan kedua perintah dari folder utama repositori. [Data sintetis](src/indodatakit/data/sample.csv) sengaja memuat beberapa kesalahan. Kedua perintah berikut menggunakan [skema yang sama](examples/schema.json).

```bash
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

Audit menghasilkan kode keluar `1`. Baris data keempat memuat tanggal yang tidak ada, wilayah ambigu, dan nominal berupa teks. Persentase di baris ketiga kosong. Perintah kedua menulis CSV baru dengan mengosongkan sel tersebut dan menampilkan rekap per kolom. Secara bawaan, program berhenti pada kesalahan pertama dan menjaga berkas keluaran sebelumnya tetap utuh.



## Pertukaran angka yang lebih aman

Tentukan format desimal sumber secara eksplisit: Indonesia atau desimal mesin fixed-point. Jangan memasukkan kembali ekspor format mesin ke parser Indonesia. Batas sel invalid mempertahankan keluaran lama jika ambang dilampaui. Contoh ini mengharapkan kolom `amount` dalam format mesin dan hanya mengekspor kolom terpilih.

```bash
indodatakit csv input.csv output.csv --schema schema.json --input-number-format machine --max-invalid 0 --errors coerce --columns id amount
```

Lihat panduan untuk pecahan persen dan keluaran Indonesia opsional. Masking bukan anonimisasi; gunakan aturan `redact` atau allowlist kolom untuk meminimalkan pengenal yang diekspor.

## Keandalan dan integritas rilis

- Fitur inti luring; akses API BPS bersifat eksplisit dan menggunakan kunci sendiri. Data wilayah adalah snapshot turunan 2025 yang ditinjau, bukan registri langsung.
- Pengujian kontrak API dan CLI lintas versi, pengujian berbasis properti, pemeriksaan lintas platform serta versi pandas, dan validasi paket ketat berjalan melalui [CI](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml).
- Distribusi menggunakan Trusted Publishing GitHub Actions terlindungi, checksum, bukti asal paket, dan audit dependensi runtime. Lihat [eksekusi rilis 1.0.0](https://github.com/wauprianto/IndoDataKit/actions/runs/53100532062) dan [daftar periksa rilis](docs/publishing.md).
- Untuk privasi, sensor atau pilih kolom eksplisit, tinjau ekspor aman spreadsheet, dan simpan artefak riset secara privat. Ini tidak menjamin anonimitas atau validitas statistik.

## Pelajari lebih lanjut

- Baca catatan rilis [1.1.0](docs/releases/1.1.0.md), [1.0.1](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.0.1), [1.0.0](https://github.com/wauprianto/IndoDataKit/releases/tag/v1.0.0), [0.2.0](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0), [RC1](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0rc1), [Beta 0.2.0b3](docs/releases/0.2.0b3.md), [Research Beta 0.3.0b1](https://pypi.org/project/indodatakit/0.3.0b1/) atau [Alpha 0.1.0](docs/releases/0.1.0.md).
- Baca [panduan Python, CLI, dan pandas](docs/guide.id.md) atau [versi Inggris](docs/guide.en.md).
- Jalankan [contoh analisis DataFrame](examples/pandas_survey.py) atau [contoh penguraian tabel BPS sintetis](examples/bps_offline.py).
- Periksa [versi dan batasan data](DATA_SOURCES.md) sebelum menggabungkan data dari tahun yang berbeda.
- Baca [catatan perubahan](CHANGELOG.md), [panduan kontribusi](CONTRIBUTING.md), dan [catatan keamanan](SECURITY.md).

IndoDataKit dikembangkan secara independen dari BPS dan Kemendagri. Pemeriksaan format tidak membuktikan identitas atau kepemilikan. Penyamaran masih menyisakan sebagian karakter. Gunakan data sintetis saat membuka isu publik.

Kode menggunakan [lisensi MIT](LICENSE). [Catatan sumber data](DATA_SOURCES.md) memuat atribusi dan ketentuan masing-masing sumber.
