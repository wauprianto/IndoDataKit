# PyPI release checklist / Daftar periksa rilis PyPI

The [1.0.0 Stable](https://pypi.org/project/indodatakit/1.0.0/), [0.2.0 Stable](https://pypi.org/project/indodatakit/0.2.0/), [Alpha 0.1.0](releases/0.1.0.md), [Beta 0.2.0b1](releases/0.2.0b1.md), [Beta 0.2.0b2](releases/0.2.0b2.md), [Beta 0.2.0b3](releases/0.2.0b3.md), and [Research Beta 0.3.0b1](https://pypi.org/project/indodatakit/0.3.0b1/) versions are immutable published releases. Never rerun publication for them. The example below is for the candidate only after explicit owner approval; it is not standing permission to publish.

For a new version, confirm the exact SHA, verify the target is absent from PyPI and use only the exact version tag. Review the protected environment tag rule and run `verify` first. The owner approves the push, tag and publication separately. This workflow requires a manual trigger.

[1.0.0 Stable](https://pypi.org/project/indodatakit/1.0.0/), [0.2.0 Stable](https://pypi.org/project/indodatakit/0.2.0/), [Alpha 0.1.0](releases/0.1.0.md), [Beta 0.2.0b1](releases/0.2.0b1.md), [Beta 0.2.0b2](releases/0.2.0b2.md), [Beta 0.2.0b3](releases/0.2.0b3.md), serta [Research Beta 0.3.0b1](https://pypi.org/project/indodatakit/0.3.0b1/) telah diterbitkan dan tidak dapat ditimpa. Jangan memublikasikan versi lama tersebut ulang. Contoh di bawah hanya berlaku setelah pemilik menyetujui kandidat; bukan izin otomatis untuk publikasi.

Untuk versi baru, konfirmasi SHA, pastikan versi target belum ada di PyPI, dan gunakan hanya tag versi yang tepat. Tinjau aturan tag pada environment yang dilindungi dan jalankan mode `verify` terlebih dahulu. Minta persetujuan pemilik secara terpisah untuk push, tag, dan publikasi. Workflow ini hanya berjalan saat dipicu secara manual.

## Trusted Publishing

| Field / Kolom | Value / Nilai |
| --- | --- |
| PyPI project | `indodatakit` |
| Provider | GitHub Actions |
| Owner | `wauprianto` |
| Repository | `IndoDataKit` |
| Workflow filename | `release.yml` |
| Environment | `pypi` |

### English

1. Check the [project](https://pypi.org/pypi/indodatakit/json), [version](https://pypi.org/pypi/indodatakit/1.0.1/json) and [index](https://pypi.org/simple/indodatakit/) again. A 404 does not guarantee name availability. If the project exists, verify ownership before doing anything else. Stop if the target version already exists.
2. In [GitHub environments](https://github.com/wauprianto/IndoDataKit/settings/environments), retain the protected `pypi` environment, select only a **tag** rule for `v1.0.1` and require the owner's review. Disable bypass. Prevent self-review only if another eligible reviewer can approve. Protect release tags against unauthorized creation or changes. Review the tag rule for each new version.
3. For a first release, use [PyPI account publishing](https://pypi.org/manage/account/publishing/) to add a pending publisher with the values above. Enter the filename alone. A pending publisher does not reserve the name. For an existing project you own, use its Publishing settings instead. No PyPI API token or repository secret is needed.
4. After the approved push and merge, check CI for the new commit. Retain the [1.0 RC1 BPS live evidence](https://github.com/wauprianto/IndoDataKit/actions/runs/53092057407) (not a new live run); if any BPS implementation, data or smoke workflow changes, run the protected live verification on the exact new main commit and remove the temporary key. Confirm the adapter integration and numeric tests on the exact new candidate. Run **PyPI release** in `verify` mode on `main`. Review the resulting wheel, sdist and SHA-256 values. After separate approval, tag that exact reviewed commit `v1.0.1`. Run verification again on the tag.
5. Only with publication approval, dispatch `publish` on that tag. Check the commit and the build summary for this run before approving the environment. The publish job downloads this run's verified artifact by ID, without rebuilding. Only that job requests an OIDC token.
6. Check both files, project links, attestations and hashes on PyPI against the publishing run. In a fresh environment run the installation checks below. If only one upload succeeded, inspect PyPI before retrying. Never replace a published file or move the tag.

### Bahasa Indonesia

1. Periksa kembali [proyek](https://pypi.org/pypi/indodatakit/json), [versi](https://pypi.org/pypi/indodatakit/1.0.1/json), dan [indeks](https://pypi.org/simple/indodatakit/). Respons 404 belum menjamin nama bisa dipakai. Jika proyek muncul, pastikan akun pemiliknya benar. Hentikan proses jika versi target sudah ada.
2. Di [pengaturan GitHub](https://github.com/wauprianto/IndoDataKit/settings/environments), pertahankan environment `pypi` yang dilindungi. Izinkan hanya aturan **tag** `v1.0.1`, wajibkan tinjauan pemilik, dan nonaktifkan opsi melewati persetujuan. Aktifkan pencegahan tinjauan sendiri hanya bila ada peninjau lain yang berwenang. Lindungi tag rilis dari pembuatan atau perubahan tanpa izin. Perbarui aturan tag untuk versi berikutnya.
3. Untuk penerbitan pertama, tambahkan *pending publisher* di [pengaturan akun PyPI](https://pypi.org/manage/account/publishing/) sesuai tabel. Isi nama berkas saja. Pendaftaran ini tidak memesan nama proyek. Jika proyek sudah ada dan milik Anda, gunakan pengaturan Publishing proyek tersebut. Tidak perlu menyimpan token API PyPI di GitHub.
4. Setelah push dan merge disetujui, periksa CI commit baru. Pertahankan [bukti BPS live 1.0 RC1](https://github.com/wauprianto/IndoDataKit/actions/runs/53092057407) sebagai bukti historis (bukan uji live baru); bila implementasi BPS, data, atau workflow pengujian berubah, jalankan uji live terlindungi pada commit main baru dan hapus secret uji. Validasi integrasi adapter dan pengujian numerik pada kandidat baru yang tepat. Jalankan **PyPI release** dalam mode `verify` pada `main`. Tinjau wheel, arsip sumber, dan SHA-256. Setelah tag disetujui, beri tag `v1.0.1` pada commit yang sudah ditinjau. Ulangi verifikasi pada tag.
5. Setelah publikasi disetujui, jalankan mode `publish` pada tag tersebut. Periksa commit dan ringkasan build pada eksekusi ini sebelum menyetujui deployment. Job publikasi mengunduh artefak yang sudah diuji berdasarkan ID tanpa membangun ulang. Hanya job tersebut yang dapat meminta token OIDC.
6. Cocokkan kedua berkas, tautan proyek, bukti asal paket, dan hash PyPI dengan eksekusi publikasi. Uji instalasi di lingkungan baru. Jika hanya satu unggahan berhasil, periksa status PyPI sebelum mencoba kembali. Jangan mengganti berkas yang telah terbit atau memindahkan tag.

## Verification only / Verifikasi saja

Run from the repository after the workflow reaches the default branch. Jalankan dari repositori setelah workflow tersedia di cabang utama.

```bash
gh workflow run release.yml --ref main -f mode=verify
```

## Approved publication only / Hanya setelah publikasi disetujui

```bash
gh workflow run release.yml --ref v1.0.1 -f mode=publish
```

## After publication / Setelah terbit

```bash
python -m pip install --no-cache-dir --index-url https://pypi.org/simple "indodatakit==1.0.1"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
python -m pip install --index-url https://pypi.org/simple "indodatakit[pandas]==1.0.1"
python -m pip check
```

[PyPI pending publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) · [OIDC](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [GitHub environment protection](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
