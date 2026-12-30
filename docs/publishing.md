# PyPI release checklist / Daftar periksa rilis PyPI

The steps below record the 0.1.0 Alpha release recipe. For the 0.2.0b1 candidate, use the exact version and tag `v0.2.0b1`; review the new protected environment tag rule and obtain separate owner approval before any tag or publication. Run verify mode first.

Use the [0.1.0 notes](releases/0.1.0.md) for release copy. The owner approves the push, tag and publication separately. A tag or a push alone never publishes through this workflow.

Langkah di bawah merupakan prosedur rilis Alpha 0.1.0. Untuk kandidat 0.2.0b1, gunakan versi dan tag tepat `v0.2.0b1`; tinjau aturan tag environment yang dilindungi dan minta persetujuan pemilik terpisah sebelum tag atau publikasi. Jalankan mode verify terlebih dahulu.

Gunakan [catatan 0.1.0](releases/0.1.0.md) untuk pengumuman rilis. Minta persetujuan pemilik secara terpisah untuk push, tag, dan publikasi. Workflow ini hanya berjalan saat dipicu secara manual.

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

1. Check the [project](https://pypi.org/pypi/indodatakit/json), [version](https://pypi.org/pypi/indodatakit/0.1.0/json) and [index](https://pypi.org/simple/indodatakit/) again. A 404 does not guarantee name availability. If the project exists, verify ownership before doing anything else. Stop if 0.1.0 already exists.
2. In [GitHub environments](https://github.com/wauprianto/IndoDataKit/settings/environments), create `pypi`, select only a **tag** rule for `v0.1.0` and require the owner's review. Disable bypass. Prevent self-review only if another eligible reviewer can approve. Protect release tags against unauthorized creation or changes. Review the tag rule for each new version.
3. For a first release, use [PyPI account publishing](https://pypi.org/manage/account/publishing/) to add a pending publisher with the values above. Enter the filename alone. A pending publisher does not reserve the name. For an existing project you own, use its Publishing settings instead. No PyPI API token or repository secret is needed.
4. After the approved push, check CI for the new commit. Run **PyPI release** in `verify` mode on `main`. Review the resulting wheel, sdist and SHA-256 values. After separate approval, tag that exact reviewed commit `v0.1.0`. Run verification again on the tag.
5. Only with publication approval, dispatch `publish` on that tag. Check the commit and the build summary for this run before approving the environment. The publish job downloads this run's verified artifact by ID, without rebuilding. Only that job requests an OIDC token.
6. Check both files, project links, attestations and hashes on PyPI against the publishing run. In a fresh environment run the installation checks below. If only one upload succeeded, inspect PyPI before retrying. Never replace a published file or move the tag.

### Bahasa Indonesia

1. Periksa kembali [proyek](https://pypi.org/pypi/indodatakit/json), [versi](https://pypi.org/pypi/indodatakit/0.1.0/json), dan [indeks](https://pypi.org/simple/indodatakit/). Respons 404 belum menjamin nama bisa dipakai. Jika proyek muncul, pastikan akun pemiliknya benar. Hentikan proses jika versi 0.1.0 sudah ada.
2. Di [pengaturan GitHub](https://github.com/wauprianto/IndoDataKit/settings/environments), buat environment `pypi`. Izinkan hanya aturan **tag** `v0.1.0`, wajibkan tinjauan pemilik, dan nonaktifkan opsi melewati persetujuan. Aktifkan pencegahan tinjauan sendiri hanya bila ada peninjau lain yang berwenang. Lindungi tag rilis dari pembuatan atau perubahan tanpa izin. Perbarui aturan tag untuk versi berikutnya.
3. Untuk penerbitan pertama, tambahkan *pending publisher* di [pengaturan akun PyPI](https://pypi.org/manage/account/publishing/) sesuai tabel. Isi nama berkas saja. Pendaftaran ini tidak memesan nama proyek. Jika proyek sudah ada dan milik Anda, gunakan pengaturan Publishing proyek tersebut. Tidak perlu menyimpan token API PyPI di GitHub.
4. Setelah push disetujui dan dilakukan, periksa CI commit baru. Jalankan **PyPI release** dalam mode `verify` pada `main`. Tinjau wheel, arsip sumber, dan SHA-256. Setelah tag disetujui, beri tag `v0.1.0` pada commit yang sudah ditinjau. Ulangi verifikasi pada tag.
5. Setelah publikasi disetujui, jalankan mode `publish` pada tag tersebut. Periksa commit dan ringkasan build pada eksekusi ini sebelum menyetujui deployment. Job publikasi mengunduh artefak yang sudah diuji berdasarkan ID tanpa membangun ulang. Hanya job tersebut yang dapat meminta token OIDC.
6. Cocokkan kedua berkas, tautan proyek, bukti asal paket, dan hash PyPI dengan eksekusi publikasi. Uji instalasi di lingkungan baru. Jika hanya satu unggahan berhasil, periksa status PyPI sebelum mencoba kembali. Jangan mengganti berkas yang telah terbit atau memindahkan tag.

## Verification only / Verifikasi saja

Run from the repository after the workflow reaches the default branch. Jalankan dari repositori setelah workflow tersedia di cabang utama.

```bash
gh workflow run release.yml --ref main -f mode=verify
```

## Approved publication only / Hanya setelah publikasi disetujui

```bash
gh workflow run release.yml --ref v0.1.0 -f mode=publish
```

## After publication / Setelah terbit

```bash
python -m pip install --no-cache-dir --index-url https://pypi.org/simple "indodatakit==0.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
python -m pip install --index-url https://pypi.org/simple "indodatakit[pandas]==0.1.0"
python -m pip check
```

[PyPI pending publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) · [OIDC](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [GitHub environment protection](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
