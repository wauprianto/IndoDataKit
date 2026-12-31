"""Enforce individual line and branch coverage floors from coverage JSON."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--lines", type=float, default=93.0)
    parser.add_argument("--branches", type=float, default=90.0)
    args = parser.parse_args()
    if not (0 <= args.lines <= 100 and 0 <= args.branches <= 100):
        parser.error("Coverage floors must be in [0, 100]")
    report = json.loads(args.report.read_text(encoding="utf-8"))
    totals = report["totals"]
    if not report["meta"]["branch_coverage"]:
        raise SystemExit("Expected a report generated with coverage --branch")
    if totals["num_statements"] <= 0 or totals["num_branches"] <= 0:
        raise SystemExit("Coverage data must contain statements and branches")
    lines = 100 * totals["covered_lines"] / totals["num_statements"]
    branches = 100 * totals["covered_branches"] / totals["num_branches"]
    print(f"Line coverage: {lines:.2f}% (floor {args.lines:g}%)")
    print(f"Branch coverage: {branches:.2f}% (floor {args.branches:g}%)")
    if lines < args.lines or branches < args.branches:
        raise SystemExit("Coverage floor not met")


if __name__ == "__main__":
    main()
