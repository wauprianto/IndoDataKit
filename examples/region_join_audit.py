"""Reproducible join study using the actual bundled administrative snapshot.

Numeric measurements below are counts of reference mappings, not official
BPS statistics. No personal/survey data or API key is used.
"""

import json

from indodatakit import datasets, reference, region


def main():
    audit = reference.audit_regions()
    if not audit["valid"]:
        raise ValueError("Reference data audit failed")
    pairs = datasets.load("crosswalk")
    mismatches = [row for row in pairs if row["bps"] != row["kemendagri"]]
    # An identical identifier is not a guarantee of same system semantics.
    collisions = 0
    for row in mismatches:
        try:
            other = region.by_code(row["bps"], system="kemendagri")
        except ValueError:
            continue
        if other.kemendagri != row["kemendagri"]:
            collisions += 1
    jakarta = region.by_code("3171", system="bps")
    wrong = region.by_code("3171", system="kemendagri")
    print(json.dumps({
        "snapshot": audit["snapshot"],
        "mapping_count": len(pairs),
        "different_codes": len(mismatches),
        "wrong_region_if_joining_existing_same_literal": collisions,
        "example": {"code": "3171", "bps": jakarta.name, "kemendagri": wrong.name,
                    "correct_kemendagri": jakarta.kemendagri},
        "limitations": audit["limitations"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
