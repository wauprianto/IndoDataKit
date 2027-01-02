# IndoDataKit 1.1.0 · conda-forge candidate

This recipe builds the [released Python source archive](https://pypi.org/project/indodatakit/1.1.0/#files) with its published SHA-256. Only the standard-library core is included. The [regional snapshot](../../DATA_SOURCES.md) and both upstream MIT notices must accompany redistribution. The 552 code pairs describe a historical reference, revision r2.

The [Linux verification workflow](../../.github/workflows/conda-check.yml) tests import, installed version, dependencies and the CLI lookup from BPS `3171` to Kemendagri `3174`. Its temporary artifact is for testing. It does not publish to a channel.

From the repository root with Rattler Build 0.82.0, run the following in a clean workspace.

```sh
rattler-build build --recipe packaging/conda/recipes/indodatakit/recipe.yaml --variant-config packaging/conda/variants.yaml -c conda-forge --output-dir output
```

The local variant pins a Python 3.11 build environment. The Python package itself supports 3.10 and later. For a future [staged-recipes submission](https://conda-forge.org/docs/maintainer/adding_pkgs/), use only [recipes/indodatakit/recipe.yaml](recipes/indodatakit/recipe.yaml) and the channel's current pins. Review the source URL, checksum and data licenses on each change of release.

## Bahasa Indonesia

Resep ini mengemas inti IndoDataKit 1.1.0 dari arsip sumber PyPI. Pengujian Linux memeriksa hasil instalasi dan konversi kode Jakarta Selatan. Simpan kedua lisensi data dan catatan asal data wilayah. Artefak sementara dapat dipakai untuk pengujian. Ketersediaan publik di conda-forge memerlukan peninjauan resep dan penerbitan oleh kanal tersebut.
