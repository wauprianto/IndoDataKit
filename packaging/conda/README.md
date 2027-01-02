# IndoDataKit 1.1.0 · conda-forge candidate

[Upstream PR #36491](https://github.com/conda-forge/staged-recipes/pull/36491) was opened on 2 January 2027 with the exact recipe tested in [the Linux build](https://github.com/wauprianto/IndoDataKit/actions/runs/53286470259). Channel publication still requires upstream review and a feedstock build.

This recipe builds the [released Python source archive](https://pypi.org/project/indodatakit/1.1.0/#files) with its published SHA-256. Only the standard-library core is included. The [regional snapshot](../../DATA_SOURCES.md) and both upstream MIT notices must accompany redistribution. The 552 code pairs describe a historical reference, revision r2.

The [Linux verification workflow](../../.github/workflows/conda-check.yml) tests import, installed version, dependencies and the CLI lookup from BPS `3171` to Kemendagri `3174`. Its temporary artifact is for testing. It does not publish to a channel.

From the repository root with Rattler Build 0.82.0, run the following in a clean workspace.

```sh
rattler-build build --recipe packaging/conda/recipes/indodatakit/recipe.yaml --variant-config packaging/conda/variants.yaml -c conda-forge --output-dir output
```

The local variant pins a Python 3.11 build environment. The Python package itself supports 3.10 and later. Only [recipes/indodatakit/recipe.yaml](recipes/indodatakit/recipe.yaml) was submitted. The channel uses its own current pins. Review the source URL, checksum and data licenses on each change of release.

## Bahasa Indonesia

[Pengajuan #36491](https://github.com/conda-forge/staged-recipes/pull/36491) sedang ditinjau oleh conda-forge. Periksa paket yang diterbitkan kanal dalam lingkungan baru sebelum mengumumkan ketersediaannya.

Resep ini mengemas inti IndoDataKit 1.1.0 dari arsip sumber PyPI. Pengujian Linux memeriksa hasil instalasi dan konversi kode Jakarta Selatan. Simpan kedua lisensi data dan catatan asal data wilayah. Artefak sementara dapat dipakai untuk pengujian. Ketersediaan publik di conda-forge memerlukan peninjauan resep dan penerbitan oleh kanal tersebut.
