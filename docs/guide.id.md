# Panduan pengguna IndoDataKit

[English](guide.en.md) · [Bahasa Indonesia](guide.id.md) · [Instalasi](../README.id.md) · [Versi data](../DATA_SOURCES.md)

Jalankan contoh dari folder utama repository setelah instalasi. Baca nomor telepon dan kode wilayah sebagai teks agar angka nol di depan tetap tersimpan.

## 1. Pilih aturan

Panggil `clean.date(nilai)` atau gunakan nama aturan yang sama dalam skema JSON. Fungsi tunggal memunculkan `ValueError` jika masukan tidak didukung. Pengolahan tabel membedakan nilai kosong dari kesalahan format.

| Aturan | Masukan | Hasil |
| --- | --- | --- |
| `currency` | `(Rp 1.250,50)` | `Decimal('-1250.50')` |
| `number` | `1.234,5` | `Decimal('1234.5')` |
| `percent` | `12,5%` | `Decimal('0.125')` |
| `date` | `17 Agustus 2026` | `2026-08-17` |
| `datetime` | `17/8/2026 08:30 WITA` | `2026-08-17T08:30:00+08:00` |
| `province` | `Jateng` | `Jawa Tengah` |
| `regency` | `Kab. Bogor` | `Kabupaten Bogor` |
| `bps_to_kemendagri` | `3171` | `3174` |
| `kemendagri_to_bps` | `31.74` | `3171` |
| `address` | `Jl. Melati No. 1` | `Jalan Melati Nomor 1` |
| `postal_code` | `40123` | `'40123'` |
| `phone` | `0812-3456-7890` | `+6281234567890` |
| `text` | `Bali    Barat` | `Bali Barat` |
| `yes_no` | `tdk` | `False` |
| `mask_email` | `demo@example.invalid` | `d***@example.invalid` |
| `mask_phone` | `0812-3456-7890` | `+62*******7890` |
| `mask_nik` | `9999992902000001` | `************0001` |
| `redact` | `demo@example.invalid` | `[REDACTED]` |

### Desimal dan tanggal

```python
from decimal import Decimal
from indodatakit import clean, format_number, format_rupiah, parse_date, format_date

assert clean.currency("Rp 2,5 juta") == Decimal("2500000")
assert clean.number("1.234") == 1234
assert clean.number("1,234") == Decimal("1.234")
assert format_number(Decimal("12.345"), decimals=2) == "12,35"
assert format_rupiah("1500,5", decimals=2) == "Rp1.500,50"
assert parse_date("17/8/2026").weekday() == 0
assert format_date("2026-08-17", weekday=True) == "Senin, 17 Agustus 2026"
```

Teks mengikuti format Indonesia. Titik memisahkan kelompok ribuan dan koma memisahkan pecahan. Gunakan angka Python atau `Decimal` untuk angka berformat mesin. Parser rupiah menerima Rp, IDR, tanda kurung untuk nilai negatif, akhiran `,-` pada bilangan bulat, serta rb/ribu, jt/juta, miliar/milyar, dan triliun. Singkatan `M` ditolak karena ambigu. Persentase memerlukan tanda persen. Nilai tepat di tengah dibulatkan menjauhi nol. Pilih 0–20 angka desimal.

Tanggal numerik diawali hari dan memakai tahun empat digit, kecuali format ISO YYYY-MM-DD. Nama bulan dapat disingkat. Nama hari yang dicantumkan harus sesuai. Gunakan `dates.parse_datetime` untuk memperoleh objek waktu dengan zona WIB, WITA, atau WIT yang tertulis pada masukan.

## 2. Bersihkan survei dan periksa kesalahan

```python
import json
from pathlib import Path
from indodatakit import clean_records, clean_csv
from indodatakit.datasets import rows

schema = json.loads(Path("examples/schema.json").read_text(encoding="utf-8"))
result, report = clean_records(rows("sample"), schema, errors="coerce")
assert report.rows == 4 and report.invalid == 3
assert report.columns["persen"].missing == 1
assert report.columns["kab_kota"].invalid_rows == [4]
assert result[3]["kab_kota"] is None

audit = clean_csv("src/indodatakit/data/sample.csv", None, schema, errors="coerce")
assert report == audit
print(json.dumps(report.as_dict(), indent=2))
```

Setiap baris memetakan nama kolom ke nilai. Hanya kolom dalam skema yang diubah. Kolom yang tidak ditemukan, aturan tak dikenal, judul kolom ganda, atau bentuk baris yang rusak menghentikan proses. Laporan menghitung sel valid, kosong, dan tidak valid per kolom. `invalid` menghitung total sel bermasalah. `invalid_rows` menyimpan maksimal 20 posisi pertama per kolom, mulai dari 1 tanpa menghitung judul. Nilai mentah tidak dicantumkan.

| Pengaturan | Perilaku |
| --- | --- |
| `errors="raise"` | Bawaan. Berhenti dengan `CellError` berisi baris, kolom, dan aturan. |
| `errors="coerce"` | Ganti nilai bermasalah dengan `None` atau sel CSV kosong. Tinjau laporan sebelum analisis. |
| `None`, `""` | Dihitung sebagai nilai hilang, termasuk teks berisi spasi saja. Nol tetap valid. |
| `destination=None` | Audit tanpa menulis berkas keluaran. |

Masukan CSV memakai UTF-8 dengan atau tanpa BOM. Untuk berkas berpemisah titik koma gunakan `delimiter=";"`. Koma, tab, dan garis tegak juga didukung. Keluaran memakai titik desimal tanpa pemisah ribuan. Saat membacanya kembali, gunakan `Decimal` secara langsung. Program menyiapkan berkas di folder tujuan yang sudah ada. Secara bawaan program memakai hard link untuk mencegah penimpaan. Jika sistem berkas tidak mendukungnya, pilih tempat lain atau izinkan penggantian melalui `overwrite=True`. Berkas masukan tidak boleh dijadikan tujuan.

Untuk aplikasi spreadsheet, aktifkan secara eksplisit `clean_csv(..., spreadsheet_safe=True)` atau flag CLI `--spreadsheet-safe`. **Teks** menyerupai rumus, termasuk header dan kolom teks di luar skema, diberi apostrof di awal; angka yang sudah diproses, termasuk nominal negatif, tetap numerik. Keluaran bawaan tidak mengubah teks ini. Opsi ini mengubah teks ekspor dan dapat memberi apostrof pada nomor telepon berawalan +. Ini mitigasi, bukan jaminan pada semua aplikasi spreadsheet; impor CSV tidak tepercaya sebagai teks, dan jangan gunakan hasil spreadsheet-safe sebagai berkas pertukaran data yang belum diubah.

### pandas

```python
from indodatakit.pandas import clean_dataframe, load_dataset

source = load_dataset("sample")
frame, report = clean_dataframe(source, {"nominal": "currency", "provinsi": "province"}, errors="coerce")
assert source.loc[0, "provinsi"] == "Jabar"
assert frame.loc[0, "provinsi"] == "Jawa Barat"
print(frame.groupby("provinsi")["nominal"].count())
```

Untuk rilis stabil terbaru, gunakan `python -m pip install -U "indodatakit[pandas]"`. Untuk contoh ini, pin dengan `python -m pip install "indodatakit[pandas]==1.1.0"`. Untuk instalasi dari kode sumber lokal, jalankan `python -m pip install ".[pandas]"` di folder utama repositori.

Saat membaca CSV sendiri, gunakan `pd.read_csv(path, dtype="string", keep_default_na=False)`. Hasil mempertahankan indeks dan kolom lain. Kolom yang dibersihkan bertipe object agar dapat menyimpan desimal dan `None`. Nilai null pandas dihitung sebagai data hilang. DataFrame asal tetap utuh.

### Format eksplisit dan ekspor terkendali

Aturan numerik dapat memakai `input_number_format="machine"` untuk teks desimal fixed-point bertanda dengan titik, tanpa pengelompokan, akhiran tanda, satuan mata uang, eksponen, atau persen. Persentase format mesin sudah berupa pecahan. Format Indonesia default menggunakan notasi lokal yang ada serta tanda persen jika diperlukan. Untuk CSV, `output_number_format="indonesian"` memulihkan koma desimal dan menambahkan tanda persen pada persentase; format mesin tetap default. Jangan mengulang transformasi lain (termasuk konversi kode wilayah dan masking) pada kolom yang telah ditransformasi tanpa memeriksa skema.

`max_invalid` adalah batas **sel** invalid, bukan baris. Jika terlampaui, InvalidThresholdError menyertakan laporan dan CSV tidak dipublikasikan. Sel kosong tetap berbeda. CLI mencetak laporan dan keluar dengan kode 1 untuk ambang ini. `columns` adalah daftar kolom ekspor terpilih dan berurutan, tetapi seluruh skema terpilih tetap divalidasi. `redact` mengganti isi sel nonmissing dengan konstanta dan mempertahankan missing. Redaksi penuh pada kolom terpilih bukan anonimisasi dataset dengan sendirinya. `spreadsheet_safe=True` tetap opt-in dan tidak menjamin keamanan spreadsheet sepenuhnya.

```python
from indodatakit import clean_records

result, report = clean_records(
    [{"amount": "1.234", "fraction": "0.125", "contact": "demo@example.invalid"}],
    {"amount": "number", "fraction": "percent", "contact": "redact"},
    input_number_format="machine",
    errors="coerce",
    max_invalid=0,
)
assert str(result[0]["amount"]) == "1.234"
assert str(result[0]["fraction"]) == "0.125"
assert result[0]["contact"] == "[REDACTED]"
```

## 3. Pastikan wilayah sebelum menggabungkan data

```python
from indodatakit.region import by_code, children, convert_code, lineage, resolve, search

city = resolve("Kota Bandung", level="regency")
district = resolve("Sukasari", level="district", parent=city)
ward = by_code("32.73.01.1001", system="kemendagri")
assert ward in children(district)
assert [r.name for r in lineage(ward)] == ["Jawa Barat", "Kota Bandung", "Sukasari", "Sukarasa"]
assert convert_code("3171", source="bps", target="kemendagri") == "3174"
assert len(search("Bandung", level="regency", partial=True)) == 3
```

Gunakan tingkat `province`, `regency` untuk kabupaten/kota, `district` untuk kecamatan, dan `village` untuk desa/kelurahan. `children()` menampilkan semua provinsi. Parameter `parent` menerima wilayah induk pada tingkat mana pun di atasnya. `resolve` mengharuskan satu hasil. Jika terjadi `AmbiguousRegionError`, tinjau `.candidates`. Gunakan pencarian parsial hanya untuk menjelajah. Atribut setiap entri meliputi `name`, `level`, `kemendagri`, `bps`, dan `parent_id`. Kode induk selalu memakai Kemendagri. Kode BPS tersedia untuk dua tingkat teratas. Konversi yang tidak tersedia memunculkan kesalahan.

`datasets.rows(name)` membaca satu per satu sebagai kamus berisi teks. `datasets.load(name)` menghasilkan daftar. Pilih `provinces`, `regencies`, `districts`, `villages`, `crosswalk`, `holidays`, `sample`, atau `village_label_corrections`. Indeks dibuat saat tingkat wilayah pertama kali dicari. Gunakan `rows` agar hemat memori saat membaca desa sekali saja.

Versi 1.1.0 mempertahankan ejaan lama dari empat nama yang dikoreksi sebagai alias historis. Pencarian mengembalikan label yang ditinjau dan kode yang sama. Selalu bandingkan snapshot dan periode sumber saat bertukar data.

```python
from indodatakit.region import by_code, resolve

parent = by_code("110714", system="kemendagri")
old_name = resolve("Mesjid Gogos", level="village", parent=parent)
current = by_code("1107142046", system="kemendagri")
assert old_name == current
assert current.name == "Mesjid Gogo"
```

### Snapshot referensi berversi

Jalankan `indodatakit snapshot-manifest` untuk mendapatkan manifest r2. Pilih `--snapshot indodatakit-regions-2025-r1` untuk manifest atau metadata dataset historis yang presisi. Rekonstruksi byte CSV historis menggunakan `reference.snapshot_csv_bytes`, bukan `datasets.rows` bawaan. Direktori snapshot lokal memiliki manifest.json dan lima CSV wilayah. `validate-snapshot` menguji hash lokal dan hubungan struktur sebelum `diff-snapshots` membandingkan dua snapshot tervalidasi. Perubahan lintas kode perlu bukti eksplisit yang ditinjau; tidak ada inferensi sejarah otomatis. Lihat [provenance dataset](dataset-provenance.md).

## 4. Kalender, alamat, dan validasi

```python
from indodatakit import address, geo, holidays, phone, text, validation

item = address.parse_address("Jl. Mawar No.7 RT 2/RW 5, Bandung 40123")
assert (item.rt, item.rw, item.postal_code) == ("002", "005", "40123")
assert text.tokenize("Anak-anak, belajar!") == ["anak-anak", "belajar"]
assert text.clean_text("  IYA ", lowercase=True) == "iya"
assert phone.local_phone("+6281234567890") == "081234567890"
assert validation.is_valid_phone("081234567890", mobile_only=True)
assert validation.is_valid_postal_code("40123")
assert validation.is_valid_email("demo@example.invalid")
assert holidays.is_holiday("17 Agustus 2026")
assert holidays.business_days("2026-12-21", "2026-12-28", include_leave=True) == 3
assert geo.in_indonesia_bbox(-6.2, 106.8)
assert 100 < geo.haversine_km(-6.2, 106.8, -6.91, 107.61) < 130
```

`holidays.calendar(year)` memuat libur nasional 2026 dan 2027. Aktifkan `include_leave=True` untuk memasukkan cuti bersama. `is_business_day` memakai hari Senin hingga Jumat. `business_days` menghitung tanggal awal dan mengecualikan tanggal akhir. Seluruh hari dalam interval, termasuk tanggal awal untuk interval kosong, harus berada dalam tahun cakupan. Tanggal akhir eksklusif 2028-01-01 diizinkan bila seluruh interval berada pada 2027. Filter koordinat berbentuk persegi panjang mencakup laut dan negara tetangga. Jarak dihitung sepanjang lintasan lingkaran besar pada model bumi bulat.

Pengurai alamat mengenali singkatan umum dan kemungkinan kode pos lima angka di akhir. Aturan telepon menerima format umum seluler dan telepon tetap berawalan 0, 62, atau +62. Status aktif maupun alokasi operator tidak diperiksa. `validation.is_valid_nik` hanya memeriksa panjang, blok wilayah bukan nol, pola tanggal, dan nomor urut. Email dan kode pos diperiksa secara sintaksis. Baca [catatan privasi](../SECURITY.md) sebelum mengekspor.

## 5. Web API BPS

[Contoh luring](../examples/bps_offline.py) tidak memerlukan kunci. Untuk permintaan langsung, sediakan `BPS_API_KEY` melalui variabel lingkungan atau pengelola rahasia. Dapatkan kunci dari [portal BPS](https://webapi.bps.go.id/developer/). Ikuti [panduan API](https://webapi.bps.go.id/documentation/) dan pilih ID dari hasil layanan.

```python
from indodatakit.bps import BPSClient, observations, ATTRIBUTION

client = BPSClient(lang="ind", timeout=20, retries=2, max_retry_wait=10, request_budget=45)
domains = client.domains("prov")
variables = client.variables(domain="0000", page=1)
periods = client.periods(145, domain="0000", page=1)
raw = client.data(variable=145, period=100, domain="0000")
table = observations(raw)
print(ATTRIBUTION)
```

Contoh memakai ID dalam dokumentasi BPS. Ketersediaan dapat berubah. Gunakan ID periode dari katalog. `iter_variables(max_pages=100)` memeriksa urutan halaman, konsistensi metadata, keunikan ID variabel, dan jumlah total bila tersedia; kegagalan halaman, duplikasi, ketidaksesuaian, atau batas halaman memunculkan kesalahan. Selesaikan seluruh iterasi tanpa error sebelum menganggap katalog lengkap. `periods(..., page=2)` dan `indodatakit bps periods --variable 145 --page 2` memilih halaman periode yang diminta. `observations` mendukung tabel dinamis JSON dengan lima dimensi ID. Fungsi ini mempertahankan ID dan label, mengeluarkan kunci yang ada, dan menolak pemisahan ambigu. Masalah jaringan atau struktur respons memunculkan `BPSError`. Metode akses langsung menghasilkan kamus. Ukuran respons dibatasi 32 MiB dan pengalihan URL dinonaktifkan. Simpan domain, ID, tanggal akses, metadata, dan atribusi sumber dalam analisis.

### Ketahanan dan atribusi

Retry bawaan nol; aktifkan maksimal tiga percobaan tambahan untuk kegagalan HTTP atau jaringan sementara. Timeout soket per percobaan 0–120 detik; anggaran total jeda retry 0–60 detik. Jika Retry-After melampaui anggaran, permintaan gagal dan tidak diulang lebih awal. Respons cacat serta kesalahan autentikasi dan TLS tidak diulang. `BPSError.status_code` dan `retryable` menjelaskan kegagalan tanpa mengekspos kredensial. Opsi `request_budget` (0 < detik ≤ 600) memakai jam monotonik, membatasi percobaan dan jeda baru, serta memeriksa waktu sesudah potongan respons dan decoding. Ini anggaran lunak per permintaan HTTP, bukan seluruh halaman katalog; DNS, TLS, atau operasi soket yang terblokir tidak dapat dihentikan paksa. Untuk batas waktu keras keseluruhan workflow gunakan pengawas proses eksternal seperti workflow live-smoke terlindungi. Ini bukan kuota BPS. Lakukan permintaan sesuai izin dan kuota aplikasi.

`iter_observations(raw)` tidak mengalokasikan seluruh daftar hasil; baris awal mungkin keluar sebelum kunci yang cacat memunculkan error. `observations` tetap menghasilkan daftar lengkap. Untuk CLI, opsi `--timeout`, `--retries`, `--max-retry-wait`, dan `--request-budget` mengatur kebijakan yang sama; atribusi dicetak pada stderr dan stdout tetap JSON.

Tampilkan atribusi BPS dalam aplikasi yang menggunakan data, gunakan kredensial aplikasi terdaftar sendiri, pertahankan metadata sumber dan dapatkan persetujuan BPS untuk penggunaan WebAPI komersial. Klien dan proyek independen dari BPS. Baca [ketentuan resmi](https://webapi.bps.go.id/developer/).

### Presisi, katalog lengkap dan provenance

Tetapkan `number_mode="decimal"` pada BPSClient agar pecahan/eksponen JSON menjadi Decimal tepat di Python; mode float bawaan mempertahankan tipe hasil lama tetapi memunculkan satu `BPSPrecisionWarning` bebas kredensial per decoding yang kehilangan presisi round-trip desimal (termasuk underflow menjadi nol); 0.1 biasa tidak memicu peringatan. Perlakukan peringatan sebagai error atau pakai Decimal untuk analisis sensitif. Integer dan string dipertahankan. `observations(payload, typed=True)` memvalidasi angka hingga, teks atau null, serta label teks/null, dan mengembalikan `value_kind`. Jangan mengartikan tanda hubung, string kosong, atau string menyerupai angka sebagai nilai missing atau angka tanpa metadata indikator sebenarnya. CLI menyerialisasi Decimal sebagai string agar presisi tidak hilang.

`iter_domains`, `iter_variables`, dan `iter_periods` memeriksa urutan halaman, jumlah dan total yang dilaporkan, ID duplikat, batas halaman serta item. Iterasi harus selesai sebelum katalog dianggap tervalidasi. Gunakan permintaan terbatas sesuai ketentuan BPS. Perintah berikut memerlukan key aplikasi yang terdaftar; ID hanya contoh. Jangan menjalankannya semata-mata untuk menguji fungsi lokal.

```bash
indodatakit bps periods --variable 145 --all-pages --max-pages 10 --max-items 1000
indodatakit bps data --variable 145 --period 100 --number-mode decimal --with-metadata
indodatakit bps data --variable 145 --period 100 --number-mode decimal --with-metadata --typed-observations
```

Gunakan `data_with_metadata` untuk menyimpan payload hasil decoding asli dan provenance bebas kredensial secara terpisah (sumber, ID, bahasa, waktu, format angka, jumlah kehilangan presisi round-trip float, SHA-256 byte respons, dan atribusi). Digest mengacu pada byte yang diterima, bukan JSON yang diserialisasi ulang. Apabila kedua flag CLI digunakan, keluaran hanya berisi provenance dan observasi bertipe; simpan payload/metadata utuh secara terpisah untuk reproduksibilitas.

[Uji BPS 1.1.0 pada 1 Januari 2027](https://github.com/wauprianto/IndoDataKit/actions/runs/53109902176) memeriksa 34 ID domain, 10 ID periode, dan 70 observasi numerik. Hasil ini terbatas pada permintaan saat itu. Periksa katalog, kuota, dan atribusi sebelum mengambil data baru.

## 6. Terminal

```bash
indodatakit --help
indodatakit clean currency "1,5 juta"
indodatakit clean date "17 Agustus 2026"
indodatakit region "Bandung" --level regency
indodatakit region 3171 --system bps
indodatakit region Sukarasa --level village --parent 327301
indodatakit holidays 2027 --include-leave
indodatakit dataset provinces
indodatakit dataset-info crosswalk
indodatakit audit-regions
indodatakit audit src/indodatakit/data/sample.csv --schema examples/schema.json
indodatakit csv src/indodatakit/data/sample.csv cleaned.local.csv --schema examples/schema.json --errors coerce
```

Anda juga dapat menjalankan `python -m indodatakit`. Hilangkan nilai terakhir pada `clean` untuk membaca satu baris dari stdin. Gunakan `--delimiter tab` untuk TSV. `dataset` menghasilkan JSON Lines. `region` dan `holidays` menghasilkan larik JSON. `bps variables --domain 0000` memerlukan kunci dari lingkungan. Kode keluar `0` berarti berhasil, `1` berarti ada temuan audit atau pencarian nama kosong, dan `2` berarti pemrosesan gagal. Ekspor dengan coerce yang berhasil menghasilkan kode `0` meskipun sejumlah nilai dikosongkan, kecuali batas sel invalid opsional terlampaui (kode `1`, keluaran tidak dikomit).

## Adapter penelitian

Baca [panduan integrasi StatCore](research.id.md) untuk kontrak permintaan lokal dan studi kasus data acuan publik.
