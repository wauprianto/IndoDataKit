# IndoDataKit for JavaScript and TypeScript

Local ESM candidate `0.1.0-alpha.1` for Node.js 22 or newer. The package is private during review. Build from this repository before importing it. It has no runtime dependencies or network calls.

```sh
cd packages/javascript
npm test
python test/parity.py
npm pack
```

The build verifies three source digests, enforces a bijection and checks parent codes. It writes the reviewed 38 provinces and 514 regencies/cities to `dist/` with the software and data licenses. The parity check requires Python 3.10+ and the source checkout. Only the prebuilt package is needed by a JavaScript consumer.

```js
import { cleanText, parseNumber, parseRupiah, parseDate, byCode, convertCode } from "@wauprianto/indodatakit";

cleanText("  Jakarta\tSelatan ");          // "Jakarta Selatan"
parseNumber("1.234,50");                   // "1234.50"
parseRupiah("(Rp 1,5 juta)");              // "-1500000"
parseDate("Sabtu, 2 Januari 2027");        // "2027-01-02"
byCode("31.74", "kemendagri").name;        // "Kota Administrasi Jakarta Selatan"
convertCode("3171", "bps", "kemendagri"); // "3174"
```

The parsers return exact fixed-point strings. Pass Indonesian notation for fractions or large amounts. Numeric arguments must be safe integers or bigint. Date parsing uses a day-first or ISO calendar date and checks an optional Indonesian weekday. Region identifiers are strings with an explicit source. A record's `parentId` is a Kemendagri code. Only the two documented administrative levels are mapped. Input fields other than free text are limited to 4,096 UTF-16 code units for strings. Invalid values throw a type or range error. Review [data provenance](NOTICE.md) before joining tables.

## Bahasa Indonesia

Kandidat ini belum terbit di npm. Jalankan perintah di atas dari repositori untuk membangun paket dan membandingkan hasilnya dengan Python. Setelah paket terpasang, aplikasi dapat berjalan luring tanpa Python.

Masukkan pecahan sebagai teks dengan koma desimal. Hasil rupiah berupa teks desimal agar jumlah besar dan angka di belakang koma tetap tepat. Verifikasi nama hari jika disertakan. Selalu sebutkan sistem kode wilayah karena angka yang sama dapat menunjuk wilayah berbeda. Tabel mencakup provinsi serta kabupaten/kota dan belum mencakup kecamatan atau desa. Contoh merujuk pada data yang dibundel, bukan layanan BPS langsung.
