"""Offline synthetic CSV streaming and warm region lookup benchmark.

No machine-specific wall-time threshold; the optional memory gate checks
Python allocation using tracemalloc, not total process RSS.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from indodatakit import __version__, clean_csv, region


def measure(n: int) -> dict:
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "source.csv"
        target = Path(tmp) / "clean.csv"
        with source.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["amount", "date", "region"])
            for i in range(n):
                writer.writerow(["invalid" if i % 10 == 0 else "Rp1.250,50",
                                 "17 Agustus 2026", "Jabar"])
        # Warm only the fixed region index, not the synthetic dataset.
        region.normalize_province("Jabar")
        tracemalloc.start()
        started = perf_counter()
        try:
            report = clean_csv(source, target, {"amount": "currency", "date": "date",
                                               "region": "province"}, errors="coerce")
            seconds = perf_counter() - started
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        if report.rows != n or report.invalid != (n + 9) // 10:
            raise AssertionError("Unexpected row counts")
        with target.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            first = next(reader)
            if first != {"amount": "", "date": "2026-08-17", "region": "Jawa Barat"}:
                raise AssertionError("Invalid benchmark output")
            if 1 + sum(1 for _ in reader) != n:
                raise AssertionError("Incomplete output")
        return {"rows": n, "invalid": report.invalid, "seconds": round(seconds, 4),
                "rows_per_second": round(n / seconds, 1),
                "peak_python_bytes": peak, "output_bytes": target.stat().st_size}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, nargs="+", default=[10000, 100000])
    parser.add_argument("--max-peak-mib", type=float, default=0,
                        help="Optional maximum Python allocation per measured run")
    args = parser.parse_args()
    if any(not 1 <= size <= 1_000_000 for size in args.rows):
        parser.error("Use 1–1,000,000 rows")
    if not 0 <= args.max_peak_mib <= 1024:
        parser.error("Use 0–1024 MiB")
    results = [measure(n) for n in args.rows]
    print(json.dumps({"indodatakit": __version__, "python": platform.python_version(),
                      "platform": platform.system(), "results": results}, indent=2))
    if args.max_peak_mib and any(r["peak_python_bytes"] > args.max_peak_mib * 1024 ** 2
                                 for r in results):
        raise SystemExit("Python allocation budget exceeded")


if __name__ == "__main__":
    main()
