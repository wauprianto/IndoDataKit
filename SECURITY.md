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

## Deliberate export profiles / Profil ekspor eksplisit

- Use the explicit numeric input and output formats in the data pipeline. Default machine CSV output uses a dot; reusing it with Indonesian numeric input can misinterpret a value. Set `input_number_format="machine"` when the source has machine-format decimals, and review nonnumeric transforms separately. To prevent unacceptable invalid-cell loss with coercion, set `max_invalid=0` (or a reviewed limit); the output is not committed when the limit is exceeded.
- Prefer `redact` for fields whose contents must not be exported. The optional CSV `columns` allowlist limits the exported fields, but does not remove the need to review identifiers in other selected cells, source files or downstream backups. Neither masking nor column filtering alone constitutes anonymization.
- BPS provenance must contain no credentials or complete request URL. Treat raw external datasets as untrusted; inspect typed observations and metadata before analysis. Do not log complete payloads containing data that your application is not permitted to disclose.

- Gunakan format angka input dan output eksplisit. CSV keluaran default memakai titik; jika dimasukkan kembali ke parser Indonesia, nilainya dapat disalahartikan. Gunakan `input_number_format="machine"` ketika sumber berformat desimal mesin dan tinjau transformasi nonnumerik secara terpisah. Untuk mencegah kehilangan nilai invalid yang tak dapat diterima saat coerce, tetapkan `max_invalid=0` (atau batas yang ditinjau); keluaran tidak dikomit jika batas dilampaui.
- Gunakan `redact` untuk kolom yang isinya tidak boleh diekspor. Allowlist CSV `columns` membatasi kolom keluaran, tetapi pengenal dalam sel terpilih lain, file sumber atau backup masih perlu ditinjau. Masking dan pembatasan kolom saja bukan anonimisasi.
- Provenance BPS tidak boleh mencakup kredensial atau URL permintaan lengkap. Perlakukan data eksternal sebagai tidak tepercaya; periksa observasi bertipe serta metadata sebelum melakukan analisis. Jangan mencatat payload lengkap yang tidak boleh diungkapkan.

## Research artifacts / Artefak penelitian

- Keep manifests, source digests, grouping labels and Request JSON private; selected observations can still identify people. Replay checks content consistency, not authorship or consent.
- Simpan manifest, digest sumber, label kelompok, dan Request JSON secara privat; observasi terpilih masih dapat mengidentifikasi individu. Verifikasi ulang menguji konsistensi isi, bukan kepemilikan atau persetujuan data.
