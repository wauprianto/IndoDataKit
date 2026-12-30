# Security and privacy / Keamanan dan privasi

## English

For a sensitive issue, use **Security → Report a vulnerability** on GitHub if available. If that option is unavailable, ask the owner for a private channel without disclosing sensitive details. Include the package version and a minimal synthetic reproducer. Keep personal records and API keys out of issues and patches.

- Store the BPS key in `BPS_API_KEY`. BPS requires it in the path. Avoid saving complete request URLs in logs or sharing HTTP traces.
- Cleaning and region lookups work offline. The BPS client contacts `webapi.bps.go.id` only when explicitly called.
- Masking leaves identifying fragments. Unselected columns pass through. Review exports and restrict access to the originals and outputs.
- For spreadsheet exports, opt into `--spreadsheet-safe` (or `spreadsheet_safe=True` in Python), which prefixes formula-like text and headers, including unselected columns. This is a best-effort mitigation that changes exported text, not a substitute for importing untrusted CSV fields as text. Local phone prefixes, formula-like values and leading zeros can otherwise be interpreted by the spreadsheet application.

## Bahasa Indonesia

Untuk masalah sensitif, gunakan **Security → Report a vulnerability** di GitHub jika tersedia. Jika opsi itu tidak tersedia, minta jalur privat kepada pemilik tanpa mengungkap detail sensitif. Sertakan versi paket dan contoh sintetis minimal. Hindari data pribadi dan kunci API pada isu maupun perubahan kode.

- Simpan kunci BPS di `BPS_API_KEY`. BPS memerlukannya pada jalur URL. Hindari mencatat URL lengkap atau membagikan rekaman permintaan HTTP.
- Pembersihan dan pencarian wilayah berjalan luring. Klien BPS menghubungi `webapi.bps.go.id` hanya saat dipanggil.
- Penyamaran masih menyisakan potongan pengenal. Kolom di luar skema tetap utuh. Periksa hasil ekspor dan batasi akses ke berkas asal serta hasilnya.
- Untuk ekspor spreadsheet, aktifkan `--spreadsheet-safe` (atau `spreadsheet_safe=True` di Python), yang memberi awalan apostrof pada teks dan header menyerupai rumus, termasuk kolom di luar skema. Ini mitigasi yang mengubah teks keluaran, bukan pengganti impor CSV tidak tepercaya sebagai teks. Aplikasi dapat mengartikan awalan nomor telepon, teks menyerupai rumus, dan angka nol di depan secara berbeda.
