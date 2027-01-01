"""Measure bounded research preparation on synthetic CSV, no network or secrets."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from indodatakit import research


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", default=25_000, type=int)
    p.add_argument("--max-peak-mib", default=16, type=float)
    args = p.parse_args()
    if not 3 <= args.rows <= research.MAX_ROWS or not 0 < args.max_peak_mib <= 128:
        p.error("Use 3–25,000 rows and a positive memory cap up to 128 MiB")
    with TemporaryDirectory() as directory:
        source = Path(directory) / "synthetic.csv"
        with source.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["x", "y", "excluded"])
            writer.writerows((i, i % 97, "synthetic") for i in range(args.rows))
        tracemalloc.start()
        start = perf_counter()
        try:
            result = research.prepare_csv(source, method="pearson", columns=["x", "y"], input_number_format="machine")
            elapsed = perf_counter() - start
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        if result.manifest["rows_included"] != args.rows or result.manifest["rows_omitted"] != 0:
            raise AssertionError("Unexpected benchmark row count")
        print(json.dumps({"rows": args.rows, "seconds": round(elapsed, 4), "rows_per_second": round(args.rows/elapsed, 2),
                          "peak_python_bytes": peak, "input_bytes": source.stat().st_size,
                          "request_bytes": len(result.request_json().encode("utf-8"))}, indent=2))
        if peak > args.max_peak_mib * 1024**2:
            raise SystemExit("Research adapter exceeded Python allocation budget")


if __name__ == "__main__":
    main()
