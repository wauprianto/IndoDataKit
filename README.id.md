# IndoDataKit

**Bahasa Indonesia** · [English](README.md) · [Panduan](docs/guide.id.md) · [Sumber data](DATA_SOURCES.md) · [Kontribusi](CONTRIBUTING.md)

[![Pengujian cabang utama](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml)
[![PyPI releases](https://img.shields.io/pypi/v/indodatakit?include_prereleases)](https://pypi.org/project/indodatakit/#history)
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

**IndoDataKit 1.0.0rc1** adalah kandidat rilis 1.0 pertama, berbasis [0.3.0b1 Beta](https://pypi.org/project/indodatakit/0.3.0b1/) dan [0.2.0 Stable](https://pypi.org/project/indodatakit/0.2.0/). Kandidat ini menetapkan kontrak kompatibilitas dan menambahkan verifikasi ulang riset lokal. Sebelum versi kandidat tercantum di PyPI, instal kode sumber yang ditinjau (`python -m pip install .`). Gunakan pin prarilis di bawah setelah publikasi disetujui. Untuk penggunaan stabil, pilih 0.2.0.

```bash
python -m pip install "indodatakit==1.0.0rc1"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
```

Hasilnya menampilkan `indodatakit 1.0.0rc1` dan data Jakarta Selatan dengan kode Kemendagri `3174`. Fitur inti hanya membutuhkan pustaka standar Python. Untuk DataFrame, jalankan `python -m pip install "indodatakit[pandas]==1.0.0rc1"`.

Jika tetap menggunakan [Alpha 0.1.0](https://pypi.org/project/indodatakit/0.1.0/), pilih `python -m pip install "indodatakit==0.1.0"` atau `python -m pip install "indodatakit[pandas]==0.1.0"`. Perintah audit wilayah berikut memerlukan 0.2.0 atau prarilis yang kompatibel.

## Audit kode wilayah sebelum menggabungkan data

Setelah menginstal paket yang sesuai, jalankan kedua perintah ini secara luring.

```bash
python -m indodatakit dataset-info crosswalk
python -m indodatakit audit-regions
```

Perintah pertama menampilkan sumber dan checksum untuk 552 pasangan kode BPS ↔ Kemendagri (khusus provinsi dan kabupaten/kota). Perintah kedua memeriksa 91.599 entri wilayah, kode induk, dan seluruh 552 pasangan. Untuk snapshot turunan 2025 yang ditinjau, hasilnya mencakup `"valid": true` dan `"missing_mappings": 0`. Sebanyak 91.599 kode administratif dan 552 kode BPS tingkat atas sesuai dengan dokumen primer yang diperiksa secara independen. Empat nama desa dikoreksi dengan alias historis. Audit runtime hanya memeriksa konsistensi internal, bukan status hukum atau batas terkini.

[Uji BPS live RC1 yang terlindungi](https://github.com/wauprianto/IndoDataKit/actions/runs/53052634513) memvalidasi 34 ID domain, 10 ID periode dan 70 observasi numerik dalam mode Decimal, termasuk provenance tanpa kredensial. Bukti ini berlaku untuk klien RC1 yang tidak diubah, bukan pemantauan berkelanjutan atau pengujian seluruh tabel BPS. Jumlahnya dapat berubah. Baca [ketentuan BPS](https://webapi.bps.go.id/developer/) dan gunakan kunci API aplikasi terdaftar sendiri.

## Jalankan contoh untuk rilis ini

Skrip dan skema contoh memerlukan berkas sumber. Gunakan checkout yang telah ditinjau sebelum publikasi; setelah tag rilis ada, ambil tag yang sesuai melalui Git atau [unduh ZIP](https://github.com/wauprianto/IndoDataKit/archive/refs/tags/v1.0.0rc1.zip). Jika memakai ZIP, ekstrak lalu mulai dari `python examples/clean_survey.py` di folder yang memuat `pyproject.toml`.

```bash
git clone --branch v1.0.0rc1 --depth 1 https://github.com/wauprianto/IndoDataKit.git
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

Instal `statcore-labs==1.1.2` secara terpisah sebelum menjalankan analisis. Baca [panduan penelitian](docs/research.id.md) untuk verifikasi manifest, batasan dan studi kasus wilayah publik.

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

| Fitur | Cakupan 1.0.0rc1 |
| --- | --- |
| Angka lokal | Desimal presisi, rupiah, persen, singkatan besaran, dan format tampilan |
| Tanggal | Format hari-bulan-tahun, nama bulan, WIB/WITA/WIT, libur nasional 2026–2027 dan opsi cuti bersama |
| Wilayah | 38 provinsi, 514 kabupaten/kota, 7.285 kecamatan, dan 83.762 desa/kelurahan |
| Penggabungan data | Konversi BPS ↔ Kemendagri untuk provinsi serta kabupaten/kota, pemeriksaan nama ambigu, dan audit pemetaan |
| Teks dan kontak | Komponen alamat, RT/RW, nomor telepon, jawaban ya/tidak, validasi format, dan penyamaran sebagian data |
| Tabel | Kumpulan baris, CSV yang diproses bertahap, pandas, dan CLI dengan 18 aturan pembersihan |
| Statistik publik | Domain BPS, variabel, periode, tabel dinamis, opsi percobaan ulang terbatas, dan penguraian observasi secara bertahap |
| Koordinat | Jarak lintasan lingkaran besar dan pemeriksaan awal cakupan geografis |

## Pertukaran angka yang lebih aman

Tentukan format desimal sumber secara eksplisit: Indonesia atau desimal mesin fixed-point. Jangan memasukkan kembali ekspor format mesin ke parser Indonesia. Batas sel invalid mempertahankan keluaran lama jika ambang dilampaui. Contoh ini mengharapkan kolom `amount` dalam format mesin dan hanya mengekspor kolom terpilih.

```bash
indodatakit csv input.csv output.csv --schema schema.json --input-number-format machine --max-invalid 0 --errors coerce --columns id amount
```

Lihat panduan untuk pecahan persen dan keluaran Indonesia opsional. Masking bukan anonimisasi; gunakan aturan `redact` atau allowlist kolom untuk meminimalkan pengenal yang diekspor.

## Pelajari lebih lanjut

- Baca catatan rilis [1.0.0rc1](docs/releases/1.0.0rc1.md), [0.2.0](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0), [RC1](https://github.com/wauprianto/IndoDataKit/releases/tag/v0.2.0rc1), [Beta 0.2.0b3](docs/releases/0.2.0b3.md), [Research Beta 0.3.0b1](https://pypi.org/project/indodatakit/0.3.0b1/) atau [Alpha 0.1.0](docs/releases/0.1.0.md).
- Baca [panduan Python, CLI, dan pandas](docs/guide.id.md) atau [versi Inggris](docs/guide.en.md).
- Jalankan [contoh analisis DataFrame](examples/pandas_survey.py) atau [contoh penguraian tabel BPS sintetis](examples/bps_offline.py).
- Periksa [versi dan batasan data](DATA_SOURCES.md) sebelum menggabungkan data dari tahun yang berbeda.
- Baca [catatan perubahan](CHANGELOG.md), [panduan kontribusi](CONTRIBUTING.md), dan [catatan keamanan](SECURITY.md).

IndoDataKit dikembangkan secara independen dari BPS dan Kemendagri. Pemeriksaan format tidak membuktikan identitas atau kepemilikan. Penyamaran masih menyisakan sebagian karakter. Gunakan data sintetis saat membuka isu publik.

Kode menggunakan [lisensi MIT](LICENSE). [Catatan sumber data](DATA_SOURCES.md) memuat atribusi dan ketentuan masing-masing sumber.
