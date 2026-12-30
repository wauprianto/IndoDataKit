# Security and privacy / Keamanan dan privasi

## English

For a sensitive issue, use **Security → Report a vulnerability** on GitHub if available. If that option is unavailable, ask the owner for a private channel without disclosing sensitive details. Include the package version and a minimal synthetic reproducer. Keep personal records and API keys out of issues and patches.

- Store the BPS key in `BPS_API_KEY`. BPS requires it in the path. Avoid saving complete request URLs in logs or sharing HTTP traces.
- Cleaning and region lookups work offline. The BPS client contacts `webapi.bps.go.id` only when explicitly called.
- Masking leaves identifying fragments. Unselected columns pass through. Review exports and restrict access to the originals and outputs.
- Import externally supplied CSV fields as text in spreadsheets. Local phone prefixes, formula-like values and leading zeros can otherwise be interpreted by the spreadsheet application.

## Bahasa Indonesia

Untuk masalah sensitif, gunakan **Security → Report a vulnerability** di GitHub jika tersedia. Jika opsi itu tidak tersedia, minta jalur privat kepada pemilik tanpa mengungkap detail sensitif. Sertakan versi paket dan contoh sintetis minimal. Hindari data pribadi dan kunci API pada isu maupun perubahan kode.

- Simpan kunci BPS di `BPS_API_KEY`. BPS memerlukannya pada jalur URL. Hindari mencatat URL lengkap atau membagikan rekaman permintaan HTTP.
- Pembersihan dan pencarian wilayah berjalan luring. Klien BPS menghubungi `webapi.bps.go.id` hanya saat dipanggil.
- Penyamaran masih menyisakan potongan pengenal. Kolom di luar skema tetap utuh. Periksa hasil ekspor dan batasi akses ke berkas asal serta hasilnya.
- Impor kolom CSV dari luar sebagai teks di aplikasi pengolah angka. Aplikasi dapat mengartikan awalan nomor telepon, teks menyerupai rumus, dan angka nol di depan secara berbeda.
