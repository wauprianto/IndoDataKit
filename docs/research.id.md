# Adapter penelitian lokal: IndoDataKit × StatCore

IndoDataKit 1.1.0 menyiapkan masukan untuk tujuh metode StatCore secara luring pada Python 3.10+. Penyiapan tidak memerlukan StatCore dan tidak memilih metode secara otomatis. Untuk menjalankan analisis, gunakan lingkungan Python 3.11+ terpisah dengan `python -m pip install "indodatakit==1.1.0" "statcore-labs==1.2.0"`.

[CI rilis](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) menguji StatCore 1.1.2 dan 1.2.0 secara terpisah. [CI saat ini](../.github/workflows/ci.yml) menguji 1.2.1 dan 1.2.3 setelah rilis serta memastikan setiap permintaan dapat dibuat ulang dari CSV dan manifest asli. [Pengujian integrasi](../tests/test_v03_research.py) memeriksa ketujuh bentuk masukan, termasuk membandingkan kedua batas interval kepercayaan 95% untuk rata-rata dengan SciPy. Pertahankan `statcore_tested_version` pada `1.2.0` di manifest rilis 1.1.0. Baca `provenance.sdk` pada hasil untuk mengetahui versi mesin yang menjalankan analisis.

| Metode | Kolom | Desain data |
| --- | --- | --- |
| `describe` | 1 | Ringkasan deskriptif, minimal 1 observasi |
| `ci.mean`, `ttest.one` | 1 | Observasi independen, minimal 2; uji rata-rata dapat menentukan `--mu` |
| `ttest.welch` | 1 numerik + satu kolom kelompok | Dua label berbeda berurutan eksplisit, minimal 2 observasi per kelompok |
| `ttest.paired` | 2 numerik berurutan | Pasangan pada baris yang sama, minimal 2 pasangan lengkap |
| `pearson`, `spearman` | 2 numerik berurutan | Pasangan pada baris yang sama, minimal 3 pasangan lengkap |

Periksa desain sampel, satuan, independensi, pasangan, serta asumsi metode. Periksa status, peringatan dan effect size dari StatCore. Adapter tidak menjamin validitas inferensi atau mendeteksi bias seleksi, duplikasi atau confounding. A/B pada Welch mengikuti label yang diberikan; pada pasangan mengikuti urutan kolom. Label di luar dua kelompok ditolak, bukan difilter diam-diam.

## Contoh CSV sintetis

Simpan data sintetis berikut sebagai `study.csv` berformat UTF-8 di folder kosong. Gunakan titik koma sebagai pemisah kolom agar koma desimal tetap terbaca.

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

Pilih aturan `number`, `currency`, atau `percent` sesuai urutan kolom. Format `machine` memakai titik desimal tanpa pemisah ribuan atau satuan. Persen harus sudah berbentuk pecahan. Penyiapan menolak nilai yang tidak valid, label asing, dan struktur CSV yang rusak. Opsi `--missing omit` hanya mengeluarkan nilai kosong. Untuk pengamatan berpasangan, seluruh pasangan dikeluarkan bersama.

```bash
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output request > request.json
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output manifest > manifest.json
indodatakit research study.csv --method ttest.welch --columns amount --rules currency --group-column group --group-labels A B --delimiter ';' --input-number-format indonesian --output bundle > bundle.json
indodatakit research-verify study.csv --bundle bundle.json
statcore run --input request.json
```

Periksa hasilnya dengan [contoh Welch StatCore](https://github.com/wauprianto/StatCore/blob/main/docs/tutorial-id.md). Selisih rata-rata A − B adalah Rp6,40 dengan interval kepercayaan 95% sekitar Rp0,636 sampai Rp12,164 dan nilai p dua arah sekitar 0,03377. Satuan rupiah berasal dari CSV dan harus dilaporkan bersama hasil.

`--output bundle` (bawaan) menulis kedua objek JSON. `--output request` menulis bentuk `{method, params}` yang dapat dijalankan StatCore CLI, API, dan format Request Studio. Jangan unggah observasi privat kepada pihak luar. Dalam Python, lakukan penyiapan sekali agar request dan manifest berasal dari snapshot byte yang sama.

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
print(result.summary(locale='id'))
```

Cocokkan hash SHA-256 byte sumber dengan `source_sha256`, serta hash JSON request kanonis UTF-8 dengan `request_sha256`. Format kanonis memakai urutan kunci terurut, tanpa whitespace tambahan, dan tanpa NaN. Serializer menolak perubahan isi request yang tak sesuai manifest. Manifest mencatat pilihan kolom dan aturan, label kelompok, format angka, pemisah, opsi dan hitungan baris. Simpan hasil beserta provenance mesin dan versi untuk pengulangan analisis. Hash bukan autentikasi asal atau persetujuan pemilik data; perubahan dict secara manual tidak disarankan. Simpan privat semua artefak termasuk observasi numerik, label dan digest sumber. Kolom yang tidak dipilih tidak ikut diekspor, pesan kesalahan hanya memuat nomor baris tanpa nilai mentah. Redaksi bukan anonimisasi.

## Batas numerik

Angka disiapkan lewat Decimal terlebih dahulu, baru float64 apabila `Decimal(str(float(value))) == value`. Bilangan bulat di atas 2^53−1, nilai nonfinite, magnitudo di atas 1e100 atau bukan nol di bawah 1e−150 ditolak. Ini pemeriksaan round-trip desimal, bukan klaim aritmetika biner eksak. Skala ekstrem, ties, varians nol dan signifikansi tetap harus diperiksa dalam StatCore. Maksimum 8 MiB CSV dan 25.000 baris (bisa diperkecil); penyiapan menyimpan snapshot byte terbatas dan array numerik, bukan ekstraksi tanpa batas.

## Studi kasus data acuan publik

Dari checkout yang ditinjau dengan StatCore terinstal: `python examples/research_region_case.py`. Skrip menghitung kecamatan per kabupaten/kota dari snapshot 2025 r2, lalu menjalankan ringkasan deskriptif terpisah untuk Jawa Barat dan Jawa Tengah. Ini sensus struktur wilayah dalam snapshot, bukan sampel penduduk; inferensi populasi atau kausalitas tidak diklaim. Tidak mencampur sistem kode BPS dan Kemendagri. Provenance berisi manifest dua sumber, hash CSV turunan dan request.

| Wilayah | Jumlah kabupaten/kota | Rata-rata kecamatan | Median | Min–maks |
| --- | ---: | ---: | ---: | --- |
| Jawa Barat | 27 | 23,2222 | 26 | 3–47 |
| Jawa Tengah | 35 | 16,4571 | 17 | 3–27 |

Angka mengacu snapshot turunan 2025, bukan status hukum terkini. Lihat [sumber data](../DATA_SOURCES.md). Studi kasus ini berjalan luring. [Uji Web API BPS 1.1.0](releases/1.1.0.md) dilakukan terpisah.

## Verifikasi ulang artefak riset

Gunakan CSV asli dan bundel privat untuk memeriksa semua parameter
persiapan dan request kanonik dengan menghitung ulang dari sumber:

```bash
indodatakit research-verify study.csv --bundle bundle.json
indodatakit research-verify study.csv --request request.json --manifest manifest.json
```

API Python: `research.verify_csv(source, request_mapping, manifest_mapping)`,
`research.verify_bundle(source, bundle_path)`, dan
`research.verify_files(source, request_path, manifest_path)`. Hasil valid
berisi versi dan jumlah baris saja. Manifest 0.3.0b1, 1.0.0rc1, 1.0.0, dan 1.0.1 tetap didukung.
Perubahan byte sumber, termasuk kolom yang tidak dipilih, terdeteksi.
Penggantian terkoordinasi seluruh sumber dan artefak tetap dapat lolos;
ini bukan tanda tangan digital atau bukti persetujuan.

Manifest historis mempertahankan `statcore_tested_version: 1.1.2`; manifest baru 1.1.0 mencatat 1.2.0 sebagai mesin terbaru yang ditinjau. Metadata ini bukan versi mesin yang benar-benar menghitung hasil; simpan provenance hasil dan versi mesin yang digunakan secara terpisah.
