"""Run with python examples/clean_survey.py after installation."""

import json
from pathlib import Path

from indodatakit import clean_records
from indodatakit.datasets import rows
from indodatakit.region import resolve, AmbiguousRegionError


def main() -> None:
    schema = json.loads(Path(__file__).with_name("schema.json").read_text(encoding="utf-8"))
    records, report = clean_records(rows("sample"), schema, errors="coerce")
    print(json.dumps(records, indent=2, default=str, ensure_ascii=False))
    print(json.dumps(report.as_dict(), indent=2))
    assert report.invalid == 3 and report.columns["persen"].missing == 1
    # Return both codes to the analyst before joining the ambiguous survey record.
    try:
        resolve("Bandung", level="regency")
    except AmbiguousRegionError as error:
        for record in error.candidates:
            print(record.name, record.kemendagri, record.bps)


if __name__ == "__main__":
    main()
