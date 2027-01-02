# Support IndoDataKit

[GitHub Sponsors · @wauprianto](https://github.com/sponsors/wauprianto) · [Bahasa Indonesia](#bahasa-indonesia) · [Contributing](../CONTRIBUTING.md)

A regional code can be valid in two systems and still point to different cities. The same text, `1.234`, can mean one thousand two hundred and thirty-four in an Indonesian column or a value just above one in a machine-formatted export. These problems can survive a successful CSV import. IndoDataKit gives analysts checks they can run before reporting results.

## See the work

| Maintenance priority | What you can verify |
| --- | --- |
| Review regional sources and preserve historical mappings | [Run the join audit](../examples/region_join_audit.py). In the 2025-derived reference, 174 of 552 BPS codes would select the wrong region in a direct same-digit join. [Review the scope](dataset-provenance.md). |
| Keep local number parsing and CSV exports predictable | [Reproduce the survey audit](guide.en.md#2-clean-a-survey-and-inspect-failures). The sample distinguishes three invalid cells from one missing value. |
| Keep research examples usable in both languages | [Prepare and replay a Welch test](research.en.md) with the same data and assumptions in [Bahasa Indonesia](research.id.md). |

[**Sponsor Prian on GitHub**](https://github.com/sponsors/wauprianto) to help maintain these checks, compare new reference sources and document changes in both languages. Follow the [release history](../CHANGELOG.md), [test runs](https://github.com/wauprianto/IndoDataKit/actions/workflows/ci.yml) and [1.1.0 evidence](releases/1.1.0.md).

The same profile also features [StatCore](https://github.com/wauprianto/StatCore). Support is voluntary. Anyone can use the [MIT-licensed code](../LICENSE) and review the [data terms](../DATA_SOURCES.md). Sponsorship carries no guarantee of a release date, current boundaries, data access or preferential review.

## Bahasa Indonesia

Kode BPS `3171` menunjuk Jakarta Selatan. Kode Kemendagri dengan angka yang sama menunjuk Jakarta Pusat. Dalam [audit pemetaan](../examples/region_join_audit.py) pada data acuan turunan 2025, 174 dari 552 kode BPS bisa salah wilayah jika dicocokkan berdasarkan angka saja.

[Dukung Prian melalui GitHub Sponsors](https://github.com/sponsors/wauprianto) untuk membantu pekerjaan berikut.

- Memeriksa sumber wilayah dan mendokumentasikan [perubahan kode serta ejaan](dataset-provenance.md).
- Menjaga konsistensi pengolahan angka, termasuk [audit berkas survei](guide.id.md#2-bersihkan-survei-dan-periksa-kesalahan) yang membedakan data kosong dan data tidak valid.
- Memelihara [contoh riset dua bahasa](research.id.md) yang bisa diulang tanpa mengirim data pribadi.

Lihat [catatan perubahan](../CHANGELOG.md) dan [hasil pengujian rilis](releases/1.1.0.md). Dukungan bersifat sukarela. Jadwal rilis, hak akses data, dan keputusan peninjauan tetap terpisah dari pendanaan.

## Contribute a case / Sumbangkan contoh

[Open an issue](https://github.com/wauprianto/IndoDataKit/issues/new/choose) with the package version, a synthetic input, the expected output and the actual result. For a regional correction, cite the source, date and code system. Use the [private channel](../SECURITY.md) for sensitive reports.

Gunakan data sintetis. Untuk koreksi wilayah, sertakan sumber, tahun acuan, dan sistem kode. Jangan lampirkan data responden, NIK, kunci API, atau URL permintaan yang mengandung kredensial. Baca [panduan kontribusi](../CONTRIBUTING.md).
