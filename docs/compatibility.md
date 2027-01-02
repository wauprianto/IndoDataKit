# IndoDataKit 1.x compatibility policy

The stable contract covers the documented Python API and CLI. [The compatibility check](../tools/api_contract.py) compares root exports, parameter order, kinds and defaults, cleaning rules, CLI commands and options, and recorded research methods. Run `python tools/api_contract.py` from the repository root with the target package installed.

The [six stored baselines](../tests/contracts) cover 0.2.0, 0.3.0b1, 1.0.0rc1, 1.0.0, 1.0.1 and 1.1.0. Preserve the recorded fixtures when updating documentation. New optional keyword-only parameters may be appended. Removing, reordering or changing the defaults of existing parameters fails the check. Numeric, regional, CSV, pandas and CLI regression tests exercise behavior on selected examples.

- Keep the Python 3.10+ standard-library core. pandas is optional, with
  the existing 2.0 minimum tested alongside newer versions. StatCore 1.1.2 and 1.2.0
  are separately tested optional Python 3.11+ engines. The [1.1.0 release checks](https://github.com/wauprianto/IndoDataKit/actions/runs/53108255302) stop at StatCore 1.2.0. [Current CI](../.github/workflows/ci.yml) also tests 1.2.1 and 1.2.3. The published manifest baseline remains 1.2.0. See [replay and version metadata](research.en.md).
- For all releases after 1.0.0, document compatible additions in minor releases and
  fixes in patch releases. For intentional incompatible changes, provide
  a deprecation/migration guide and a new major release. Security fixes
  may reject unsafe or invalid inputs; document the rationale.
- Preserve explicit numeric formats, exact Decimal handling, CSV error
  budgets, privacy limitations, and source snapshot identifiers.
- Dataset revisions are separately versioned. Never claim the reviewed
  2025-derived snapshot is live legal geography. BPS is an external API
  with independent availability, terms and schemas.
- Keep the v1 research manifest schema 1.0 and seven request shapes.
  Changes to semantics require a new schema identifier. Verification
  accepts 0.3.0b1, 1.0.0rc1, 1.0.0, 1.0.1 and the current 1.1.0; future versions must explicitly
  test compatibility with older artifacts.
- Do not rely on underscored names, private dict internals, ordering of
  unrelated JSON fields or incidental error wording.
- Require fresh release validation on Linux, Windows, macOS, source
  distribution and wheel, optional pandas and StatCore integration,
  security and data checks before each release. Record failures/skips and
  externally unverified behavior. Do not publish a candidate as stable
  just because a version identifier changes.

## Bahasa Indonesia

Kontrak seri 1.x mencakup API Python dan CLI yang terdokumentasi. `python tools/api_contract.py` membandingkan versi terpasang dengan enam acuan, dari 0.2.0 hingga 1.1.0. Perubahan yang tidak kompatibel memerlukan panduan migrasi dan versi mayor baru.

Fitur inti mendukung Python 3.10+ dan berjalan luring tanpa dependensi pihak ketiga. pandas bersifat opsional. Untuk [analisis riset](research.id.md), CI rilis 1.1.0 menguji StatCore 1.1.2 dan 1.2.0 secara terpisah pada Python 3.11+. [CI saat ini](../.github/workflows/ci.yml) juga menguji 1.2.1 dan 1.2.3. Acuan dalam manifest rilis tetap 1.2.0. Simpan versi mesin yang dipakai bersama hasil analisis.

Data acuan memiliki versi sendiri dan BPS adalah layanan eksternal. Verifikasi manifest hanya memeriksa apakah sumber dan pilihan yang sama menghasilkan masukan yang sama. Tinjau asumsi analisis dan persetujuan penggunaan data secara terpisah.
