# Contributing / Berkontribusi

## English

Issues and pull requests are welcome in English or Indonesian. Start with a failing synthetic example. Useful contributions include verified regional corrections, date spellings and reproducible examples for Indonesian research.

1. Fork the project and create a short-lived branch from `main`.
2. Prepare a virtual environment using the commands below. Run the suite before and after editing.
3. Add a regression test, update both guides and describe the change in the pull request.
4. For geographic or calendar updates, link the authoritative source, reference period and redistribution terms. Report changed IDs, counts, ambiguous names and affected parent mappings. Review the diff before updating `tools/verify_data.py`. Keep upstream notices intact.

Use synthetic identifiers and reserved domains such as `example.invalid`. Never include survey respondents, credentials, private logs or unredacted screenshots. See [security and privacy](SECURITY.md). Be specific and respectful in reviews. Explain the data problem and avoid personal criticism.

## Bahasa Indonesia

Isu dan pull request boleh ditulis dalam bahasa Indonesia atau Inggris. Mulailah dengan contoh sintetis yang memperlihatkan masalah. Kontribusi dapat berupa koreksi wilayah yang terverifikasi, variasi penulisan tanggal, atau contoh penelitian yang bisa diulang.

1. Buat fork dan cabang kerja dari `main`.
2. Siapkan lingkungan virtual dengan perintah di bawah. Jalankan pengujian sebelum dan sesudah mengubah kode.
3. Tambahkan pengujian untuk kasus tersebut, perbarui kedua panduan, lalu jelaskan perubahannya dalam pull request.
4. Untuk wilayah atau kalender, cantumkan sumber resmi, periode acuan, dan ketentuan distribusi ulang. Laporkan perubahan kode, jumlah baris, nama ambigu, serta relasi induk yang terdampak. Periksa selisih data sebelum memperbarui `tools/verify_data.py`. Pertahankan pemberitahuan lisensi sumber.

Gunakan pengenal sintetis dan domain contoh seperti `example.invalid`. Jangan sertakan data responden, kredensial, log pribadi, atau tangkapan layar sensitif. Baca [keamanan dan privasi](SECURITY.md). Sampaikan masukan secara spesifik dan sopan dengan berfokus pada masalah data.

## Local checks / Pengujian lokal

Create an environment / Buat lingkungan virtual

```bash
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in bash. Aktifkan melalui PowerShell atau bash sesuai sistem operasi.

```bash
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
python tools/verify_data.py
python -m build
```

For the core alone use `python -m pip install -e .` and run unittest. Untuk menguji fitur inti saja, instal tanpa ekstra. Pengujian pandas akan dilewati jika pandas tidak tersedia.

Contributions are distributed under the [MIT license](LICENSE) subject to the [data notices](DATA_SOURCES.md). Kontribusi menggunakan lisensi MIT dengan memperhatikan ketentuan sumber data.
