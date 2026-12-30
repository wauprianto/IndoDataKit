# IndoDataKit

**Bahasa Indonesia** · [English](README.md) · [Panduan](docs/guide.id.md) · [Sumber data](DATA_SOURCES.md) · [Kontribusi](CONTRIBUTING.md)

[![Pengujian](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/indodatakit)](https://pypi.org/project/indodatakit/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-326891)
[![MIT](https://img.shields.io/badge/lisensi-MIT-16826c)](LICENSE)

Bersihkan jawaban survei, ekspor transaksi, dan kode wilayah Indonesia melalui Python, pandas, atau terminal. Fitur inti berjalan luring dengan pustaka standar Python. Hanya klien opsional Web API BPS yang menggunakan jaringan.

```python
from indodatakit import clean

clean.currency("Rp1.250.000,50")   # Decimal('1250000.50')
clean.date("17 Agustus 2026")      # '2026-08-17'
clean.phone("0812-3456-7890")      # '+6281234567890'
clean.province("Jabar")            # 'Jawa Barat'
clean.bps_to_kemendagri("3171")    # '3174'
```

## Instalasi

Gunakan Python 3.10 atau lebih baru dalam lingkungan virtual. **Alpha 0.1.0 sudah terbit di [PyPI](https://pypi.org/project/indodatakit/0.1.0/).** Instal versi teruji di bawah. Kode sumber ini menargetkan kandidat Beta 0.2.0b1; baca [catatan rilis](docs/releases/0.2.0b1.md). Sebelum kandidat tersebut dipublikasikan, bangun dari checkout sumber yang ditinjau.

```bash
python -m pip install "indodatakit==0.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Hasilnya menampilkan `indodatakit 0.1.0` dan data Jakarta Selatan dengan kode Kemendagri `3174`. Untuk DataFrame gunakan `python -m pip install "indodatakit[pandas]==0.1.0"`. Fitur inti hanya membutuhkan pustaka standar Python.

### Instalasi dari GitHub

Untuk mendapatkan kode sumber terbaru dan contoh, buka terminal di folder kosong dengan Git terpasang.

```bash
git clone https://github.com/wauprianto/IndoDataKit.git
cd IndoDataKit
python -m pip install .
python -m indodatakit --version
python examples/clean_survey.py
```

Untuk mengolah DataFrame, jalankan `python -m pip install ".[pandas]"`. Di Windows, Anda bisa menggunakan `py` sebagai pengganti `python`. Jika belum memakai Git, [unduh kode sumber](https://github.com/wauprianto/IndoDataKit/archive/refs/heads/main.zip), ekstrak, lalu jalankan tiga perintah terakhir di folder yang memuat `pyproject.toml`.

## Beta: audit data sebelum penggabungan

Kandidat Beta menambahkan laporan snapshot, audit struktur, dan studi penggabungan yang dapat diulang menggunakan data administratif nyata dalam paket. Jalankan dari checkout Beta:

```bash
indodatakit dataset-info crosswalk
indodatakit audit-regions
python examples/region_join_audit.py
python tools/benchmark.py --rows 10000 100000
```

Audit memeriksa checksum, keunikan ID, kesesuaian induk, dan 552 pasangan kode yang didukung. Nama ambigu dihitung tanpa menebak wilayahnya. Snapshot wilayah 2025 tetap sama dan bukan sertifikasi versi terkini. Klien BPS opsional menambah retry berbatas yang harus diaktifkan secara eksplisit serta decoding observasi streaming. Baca [ketentuan BPS](https://webapi.bps.go.id/developer/) sebelum menggunakan kunci aplikasi terdaftar sendiri.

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

| Fitur | Cakupan versi 0.1.0 |
| --- | --- |
| Angka lokal | Desimal presisi, rupiah, persen, singkatan besaran, dan format tampilan |
| Tanggal | Format hari-bulan-tahun, nama bulan, WIB/WITA/WIT, libur nasional 2026–2027 dan opsi cuti bersama |
| Wilayah | 38 provinsi, 514 kabupaten/kota, 7.285 kecamatan, dan 83.762 desa/kelurahan |
| Penggabungan data | Konversi BPS ↔ Kemendagri untuk provinsi serta kabupaten/kota dan pemeriksaan nama ambigu |
| Teks dan kontak | Komponen alamat, RT/RW, nomor telepon, jawaban ya/tidak, validasi format, dan penyamaran sebagian data |
| Tabel | Kumpulan baris, CSV yang diproses bertahap, pandas, dan CLI dengan 17 aturan pembersihan |
| Statistik publik | Domain BPS, variabel, periode, tabel dinamis, dan penguraian observasi secara luring |
| Koordinat | Jarak lintasan lingkaran besar dan pemeriksaan awal cakupan geografis |

## Pelajari lebih lanjut

- Baca [catatan rilis 0.1.0](docs/releases/0.1.0.md).
- Baca [panduan Python, CLI, dan pandas](docs/guide.id.md) atau [versi Inggris](docs/guide.en.md).
- Jalankan [contoh analisis DataFrame](examples/pandas_survey.py) atau [contoh penguraian tabel BPS sintetis](examples/bps_offline.py).
- Periksa [versi dan batasan data](DATA_SOURCES.md) sebelum menggabungkan data dari tahun yang berbeda.
- Baca [catatan perubahan](CHANGELOG.md), [panduan kontribusi](CONTRIBUTING.md), dan [catatan keamanan](SECURITY.md).

IndoDataKit dikembangkan secara independen dari BPS dan Kemendagri. Pemeriksaan format tidak membuktikan identitas atau kepemilikan. Penyamaran masih menyisakan sebagian karakter. Gunakan data sintetis saat membuka isu publik.

Kode menggunakan [lisensi MIT](LICENSE). [Catatan sumber data](DATA_SOURCES.md) memuat atribusi dan ketentuan masing-masing sumber.
