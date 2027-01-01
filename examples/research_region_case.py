"""Public reference data case: district counts per regency in two provinces.

Descriptive census of bundled 2025 administrative units, not a sample of
people, economic output, or a claim about today's regional boundaries.
"""
import csv
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from indodatakit import datasets, reference, research


def prepare_cases():
    counts = Counter(row["regency_id"] for row in datasets.rows("districts"))
    provinces = {"32": "Jawa Barat", "33": "Jawa Tengah"}
    prepared = {}
    with TemporaryDirectory() as directory:
        for code, province in provinces.items():
            source = Path(directory) / "district-counts.csv"
            with source.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["districts_per_regency"])
                writer.writerows([counts[row["id"]]] for row in datasets.rows("regencies") if row["province_id"] == code)
            prepared[province] = research.prepare_csv(source, method="describe", columns=["districts_per_regency"],
                                                       input_number_format="machine")
    return prepared


def main():
    # StatCore is deliberately a separate optional local package (Python 3.11+).
    from statcore_labs import run_request
    cases = {}
    for province, prepared in prepare_cases().items():
        result = run_request(json.loads(prepared.request_json()))
        if result["status"] != "ok":
            raise ValueError("StatCore could not evaluate the reviewed example")
        cases[province] = {"manifest": prepared.manifest, "result": result}
    print(json.dumps({"snapshot": reference.SNAPSHOT, "region_sources": {
        name: reference.dataset_info(name) for name in ("regencies", "districts")}, "cases": cases},
        ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
