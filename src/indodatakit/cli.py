"""Command line interface. Machine-readable results go to stdout."""

import argparse
from dataclasses import asdict
import json
import sys
from typing import Any

from . import __version__, bps, clean, datasets, holidays, reference, region
from .table import clean_csv


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="indodatakit", description="Indonesian data tools / Perkakas data Indonesia")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("clean", help="Clean one value / Bersihkan satu nilai")
    p.add_argument("rule", choices=sorted(clean.RULES))
    p.add_argument("value", nargs="?", help="Read one line from stdin if omitted")

    for name, desc in (("csv", "Clean a CSV / Bersihkan CSV"), ("audit", "Audit only / Periksa tanpa menulis")):
        p = sub.add_parser(name, help=desc)
        p.add_argument("source")
        if name == "csv":
            p.add_argument("destination")
            p.add_argument("--overwrite", action="store_true")
            p.add_argument("--spreadsheet-safe", action="store_true",
                           help="Prefix formula-like text cells and headers with an apostrophe")
            p.add_argument("--errors", choices=["raise", "coerce"], default="raise")
        p.add_argument("--schema", required=True, help="JSON file with a column-to-rule mapping")
        p.add_argument("--delimiter", choices=[",", ";", "|", "tab"], default=",")

    p = sub.add_parser("region", help="Look up a code or name / Cari wilayah")
    p.add_argument("query")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--system", choices=["kemendagri", "bps"])
    group.add_argument("--level", choices=["province", "regency", "district", "village"])
    p.add_argument("--parent", help="Kemendagri parent code for a name search")
    p.add_argument("--partial", action="store_true")

    p = sub.add_parser("holidays", help="National holidays / Hari libur nasional")
    p.add_argument("year", type=int)
    p.add_argument("--include-leave", action="store_true")

    p = sub.add_parser("dataset", help="Export a dataset as JSON Lines / Ekspor data JSON Lines")
    p.add_argument("name", choices=datasets.NAMES)

    p = sub.add_parser("dataset-info", help="Inspect pinned dataset provenance / Lihat sumber data")
    p.add_argument("name", choices=datasets.NAMES)
    sub.add_parser("audit-regions", help="Audit bundled regional codes and crosswalk / Audit wilayah")

    p = sub.add_parser("bps", help="Query BPS using BPS_API_KEY / Akses BPS")
    p.add_argument("model", choices=["domains", "variables", "periods", "data"])
    p.add_argument("--domain", default="0000")
    p.add_argument("--variable")
    p.add_argument("--period")
    p.add_argument("--lang", choices=["ind", "eng"], default="ind")
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--timeout", type=float, default=20)
    p.add_argument("--retries", type=int, default=0)
    p.add_argument("--max-retry-wait", type=float, default=10)
    return parser


def _output(obj: Any) -> None:
    print(json.dumps(obj, default=str, ensure_ascii=False, allow_nan=False))


def _unique(items: list[tuple[str, Any]]) -> dict:
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate columns in schema")
    return dict(items)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "clean":
            raw = args.value if args.value is not None else sys.stdin.readline().rstrip("\r\n")
            print(clean.RULES[args.rule](raw))
        elif args.command in ("csv", "audit"):
            with open(args.schema, encoding="utf-8-sig") as stream:
                schema = json.load(stream, object_pairs_hook=_unique)
            audit = args.command == "audit"
            report = clean_csv(args.source, None if audit else args.destination, schema,
                               errors="coerce" if audit else args.errors,
                               delimiter="\t" if args.delimiter == "tab" else args.delimiter,
                               overwrite=not audit and args.overwrite,
                               spreadsheet_safe=not audit and args.spreadsheet_safe)
            _output(report.as_dict())
            if audit and report.invalid:
                return 1
        elif args.command == "region":
            if args.system:
                if args.partial or args.parent:
                    raise ValueError("--partial and --parent only apply to name searches")
                records = [region.by_code(args.query, system=args.system)]
            else:
                parent = region.by_code(args.parent, system="kemendagri") if args.parent else None
                records = region.search(args.query, level=args.level, partial=args.partial, parent=parent)
            _output([asdict(r) for r in records])
            if not records:
                return 1
        elif args.command == "holidays":
            _output([asdict(h) for h in holidays.calendar(args.year, include_leave=args.include_leave)])
        elif args.command == "dataset":
            for row in datasets.rows(args.name):
                _output(row)
        elif args.command == "dataset-info":
            _output(reference.dataset_info(args.name))
        elif args.command == "audit-regions":
            report = reference.audit_regions()
            _output(report)
            return 0 if report["valid"] else 1
        elif args.command == "bps":
            if args.model == "data" and args.page != 1:
                raise ValueError("--page is not supported by the BPS data endpoint")
            client = bps.BPSClient(lang=args.lang, timeout=args.timeout, retries=args.retries,
                                   max_retry_wait=args.max_retry_wait)
            if args.model == "domains":
                _output(client.domains(page=args.page))
            elif args.model == "variables":
                _output(client.variables(args.domain, page=args.page))
            elif args.model == "periods":
                _output(client.periods(args.variable, domain=args.domain, page=args.page))
            else:
                _output(client.data(args.variable, args.period, domain=args.domain))
            print(bps.ATTRIBUTION, file=sys.stderr)
    except (OSError, ValueError, bps.BPSError) as exc:
        print(f"indodatakit: {exc}", file=sys.stderr)
        return 2
    return 0
