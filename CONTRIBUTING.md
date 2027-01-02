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
ruff check src tests tools examples
python -m mypy src/indodatakit
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p test_b3_properties.py -v
python -m coverage run -m unittest discover -s tests
python -m coverage json -o output/coverage.json
python tools/check_coverage.py output/coverage.json
python tools/verify_data.py
python tools/benchmark.py --rows 10000 100000 --region-lookups 1000
python -m build
python -m twine check --strict dist/*
```

Create the ignored output directory before running the coverage command
(e.g. `mkdir -p output` on bash or `New-Item -ItemType Directory -Force output` on PowerShell).
Buat direktori output yang diabaikan Git sebelum membuat laporan coverage.

For the core alone use `python -m pip install -e .` and run unittest. Untuk menguji fitur inti saja, instal tanpa ekstra. Pengujian pandas akan dilewati jika pandas tidak tersedia.

Contributions are distributed under the [MIT license](LICENSE) subject to the [data notices](DATA_SOURCES.md). Kontribusi menggunakan lisensi MIT dengan memperhatikan ketentuan sumber data.


### Optional research checks / Uji riset opsional

Use separate Python 3.11+ environments for the exact StatCore versions in [release CI](.github/workflows/ci.yml). Install IndoDataKit in each environment. Run the following with 1.2.0, then repeat in the second environment with 1.1.2. The integration test checks the version before comparing the seven requests against independent results.

Gunakan dua lingkungan Python 3.11+ dengan IndoDataKit terpasang. Jalankan contoh berikut dengan StatCore 1.2.0, lalu ulangi dengan 1.1.2 di lingkungan kedua. Uji integrasi memeriksa versi lebih dahulu. Untuk versi lain, pisahkan hasil percobaan lokal dari bukti pengujian rilis.

```bash
python -m pip install "statcore-labs==1.2.0"
python -m unittest discover -s tests -p test_v03_research.py -v
python examples/research_region_case.py
```

See [support priorities and ways to help](docs/support.md) / [Dukungan dan kontribusi](docs/support.md#bahasa-indonesia).

## Engineering quality / Kualitas engineering

- CI keeps the dependency-free tests and checks the declared pandas minimum (2.0.0
  with compatible NumPy 1.26.4 on Python 3.10) as well as the newest compatible pandas
  releases resolved on other supported runners. Do not widen a dependency range
  without a compatibility test.
- Property tests use deterministic, bounded synthetic inputs and report minimized
  counterexamples. For a regression, add the failing concrete input as a unit test
  too. The quality gate checks line and branch coverage separately, not just a single
  aggregate percentage.
- The benchmark measures CSV streaming at 10k/100k rows, cold village-name index
  allocation, and 1,000 warm lookups. For a deeper local benchmark use
  `python tools/benchmark.py --rows 10000 100000 1000000 --region-lookups 10000`.
  Never publish machine-specific timings as guarantees; wall time varies and
  tracemalloc measures Python allocation, not total process RSS.
- The manual release verification produces separate CycloneDX 1.5 core and pandas
  runtime inventories from the exact tested wheel. They include the wheel SHA-256
  and resolved non-bootstrap distributions (the wheel environment excludes
  developer tools); results are deterministic for a given wheel and installed
  runtime, not evidence of bit-reproducible builds across machines. They are CI
  artifacts, not PyPI distribution files. Do not interpret this flat inventory as
  verified dependency-graph or external-package hash information. Approval and
  publication remain separate.

- CI mempertahankan pengujian tanpa dependensi serta mengecek versi minimum pandas
  2.0.0 dengan NumPy 1.26.4 di Python 3.10 dan versi terbaru yang kompatibel
  di runner lain. Jangan memperluas rentang dependency tanpa uji kompatibilitas.
- Property testing menggunakan data sintetis terukur dan deterministik, dengan
  contoh gagal yang diperkecil; simpan contoh konkret tersebut sebagai regresi.
  Ambang coverage baris dan cabang diperiksa terpisah.
- Benchmark 10 ribu/100 ribu baris, indeks desa dingin, dan 1.000 lookup hangat
  tersedia pada CI. Perintah di atas mendukung hingga 1 juta baris secara lokal.
  Waktu bergantung mesin; tracemalloc bukan pengukuran RSS total.
- Verifikasi rilis membuat inventaris runtime CycloneDX 1.5 untuk core dan pandas
  dari wheel yang diuji, beserta SHA-256 wheel. Inventaris deterministik untuk wheel
  serta lingkungan yang sama; bukan jaminan build identik lintas mesin atau graf
  dependency terverifikasi. SBOM adalah artefak CI terpisah, bukan berkas distribusi
  PyPI. Persetujuan publikasi tetap terpisah.
