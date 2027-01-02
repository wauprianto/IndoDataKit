# PyPI release checklist / Daftar periksa rilis PyPI

**[1.1.0](https://pypi.org/project/indodatakit/1.1.0/) was published on 1 January 2027.** [Tagged verification](https://github.com/wauprianto/IndoDataKit/actions/runs/53111749942) and [publication](https://github.com/wauprianto/IndoDataKit/actions/runs/53115869482) ran separately. See the [release record](releases/1.1.0.md) and [all published versions](https://pypi.org/project/indodatakit/#history). Never move a published tag or repeat a completed upload.

**Versi 1.1.0 sudah terbit di PyPI.** Gunakan langkah berikut untuk versi baru yang sudah mendapat persetujuan. Perubahan README pada cabang utama tidak mengubah deskripsi di dalam paket yang sudah dirilis.

## Trusted Publishing

| Field / Kolom | Value / Nilai |
| --- | --- |
| PyPI project | `indodatakit` |
| Provider | GitHub Actions |
| Owner | `wauprianto` |
| Repository | `IndoDataKit` |
| Workflow filename | [release.yml](../.github/workflows/release.yml) |
| Environment | `pypi` |

### English

1. Check the [project metadata](https://pypi.org/pypi/indodatakit/json), version history and [index](https://pypi.org/simple/indodatakit/). Verify ownership and stop if the intended version is present. Check version pins, bilingual examples, data notices and package links against the proposed tag.
2. Confirm the trusted publisher matches the table. Use the existing project's publishing settings. Check [environment protection](https://github.com/wauprianto/IndoDataKit/settings/environments), owner review and protection of release tags. Restrict publication to the exact approved tag. No long-lived API token is needed.
3. After the approved push and merge, confirm all CI checks on the exact main commit, including integration with each documented StatCore version. If BPS code, data or the smoke workflow changed, repeat the protected BPS check on that commit and remove the temporary key. The [1.1.0 BPS run](https://github.com/wauprianto/IndoDataKit/actions/runs/53109902176) applies only to that revision.
4. Run **PyPI release** manually in `verify` mode on main. Check the SHA, wheel, source archive, digests and package tests. After separate owner approval, tag that exact commit and repeat verification on the tag. In verify mode a skipped publish job is expected.
5. Only with separate publication approval, run `publish` on the reviewed new tag. Check that run's commit and build summary before approving its deployment to the protected environment. The publish job downloads the same run's checked artifact by ID. Only this job can request an OIDC token.
6. Compare the two published files, hashes, links and attestations against the approved run. Install from PyPI in a clean environment. If one file is missing, inspect the registry and obtain a recovery decision before retrying. Fix shipped metadata in a future release.

### Bahasa Indonesia

1. Periksa [metadata](https://pypi.org/pypi/indodatakit/json), riwayat versi, [indeks PyPI](https://pypi.org/simple/indodatakit/), dan kepemilikan proyek. Hentikan proses jika versi target sudah terbit. Cocokkan versi instalasi, contoh dua bahasa, atribusi data, dan tautan dengan tag yang diusulkan.
2. Cocokkan konfigurasi Trusted Publishing dengan tabel. Pastikan perlindungan environment `pypi`, tinjauan pemilik, dan proteksi tag tetap berlaku. Izinkan hanya tag yang disetujui. Jangan menambahkan token API jangka panjang.
3. Setelah push dan merge disetujui, periksa seluruh CI pada commit main yang sama, termasuk setiap versi integrasi StatCore. Bila implementasi BPS, data, atau alur uji berubah, ulangi pengujian BPS terlindungi pada commit baru dan hapus kunci sementara. Hasil lama hanya berlaku untuk revisi yang diuji.
4. Jalankan **PyPI release** secara manual dalam mode `verify` di main. Tinjau SHA, wheel, arsip sumber, hash, dan hasil uji paket. Setelah mendapat persetujuan terpisah, beri tag pada commit itu dan ulangi verifikasi pada tag. Pada mode ini langkah publikasi memang dilewati.
5. Jalankan `publish` pada tag baru hanya dengan persetujuan publikasi. Periksa commit dan ringkasan build sebelum menyetujui environment. Hanya job publikasi yang dapat meminta token OIDC. Job tersebut mengambil artefak berdasarkan ID dari eksekusi yang sama.
6. Cocokkan kedua berkas, hash, tautan, dan bukti asal paket. Uji instalasi dalam lingkungan baru. Jika satu berkas belum terunggah, periksa keadaan registry dan putuskan langkah pemulihan dahulu. Perbaikan metadata paket yang sudah terbit masuk ke rilis berikutnya.

## Verify the published package / Periksa paket yang sudah terbit

Use a fresh Python 3.10+ environment. These commands only install and inspect 1.1.0. Jalankan perintah berikut dalam lingkungan Python 3.10+ yang baru untuk memeriksa 1.1.0.

```bash
python -m pip install --no-cache-dir --index-url https://pypi.org/simple "indodatakit==1.1.0"
python -m indodatakit --version
python -m indodatakit region 3171 --system bps
python -m pip install --index-url https://pypi.org/simple "indodatakit[pandas]==1.1.0"
python -m pip check
```

[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/) · [OIDC](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [GitHub environment protection](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
