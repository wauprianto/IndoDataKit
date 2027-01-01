"""Command line interface. Machine-readable results go to stdout."""

import argparse
from dataclasses import asdict
import json
import sys
from typing import Any

from . import __version__, bps, clean, datasets, holidays, reference, region, research
from .table import InvalidThresholdError, clean_csv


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
            p.add_argument("--output-number-format", choices=["machine", "indonesian"], default="machine")
            p.add_argument("--columns", nargs="+", metavar="COLUMN",
                           help="Export only these columns, in the supplied order")
        p.add_argument("--input-number-format", choices=["indonesian", "machine"], default="indonesian")
        p.add_argument("--max-invalid", type=int, help="Reject a result above this invalid-cell budget")
        p.add_argument("--schema", required=True, help="JSON file with a column-to-rule mapping")
        p.add_argument("--delimiter", choices=[",", ";", "|", "tab"], default=",")

    p = sub.add_parser("research", help="Prepare a private offline StatCore request / Siapkan permintaan penelitian")
    p.add_argument("source", help="UTF-8 local CSV")
    p.add_argument("--method", required=True, choices=research.METHODS)
    p.add_argument("--columns", required=True, nargs="+")
    p.add_argument("--rules", nargs="+", choices=["number", "currency", "percent"],
                   help="Numeric rules in column order; default is number")
    p.add_argument("--input-number-format", required=True, choices=["indonesian", "machine"])
    p.add_argument("--group-column")
    p.add_argument("--group-labels", nargs=2, metavar=("A", "B"))
    p.add_argument("--missing", choices=["raise", "omit"], default="raise")
    p.add_argument("--delimiter", choices=[",", ";", "|", "tab"], default=",")
    p.add_argument("--max-rows", type=int, default=research.MAX_ROWS)
    p.add_argument("--alpha", type=float)
    p.add_argument("--alternative", choices=["two-sided", "less", "greater"])
    p.add_argument("--mu", type=float)
    p.add_argument("--output", choices=["request", "manifest", "bundle"], default="bundle",
                   help="Request JSON is directly replayable in StatCore; store privately")

    p = sub.add_parser("research-verify", help="Reproduce a saved research request from local CSV")
    p.add_argument("source")
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--bundle", help="Saved research bundle JSON")
    choice.add_argument("--request", help="Saved StatCore request JSON (requires --manifest)")
    p.add_argument("--manifest", help="Saved research manifest JSON (with --request)")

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
    p.add_argument("--snapshot", choices=[reference.HISTORICAL_SNAPSHOT, reference.SNAPSHOT],
                   default=reference.SNAPSHOT, help="Select historical r1 or reviewed r2 metadata")
    sub.add_parser("audit-regions", help="Audit bundled regional codes and crosswalk / Audit wilayah")
    p = sub.add_parser("snapshot-manifest", help="Describe a bundled regional snapshot")
    p.add_argument("--snapshot", choices=[reference.HISTORICAL_SNAPSHOT, reference.SNAPSHOT],
                   default=reference.SNAPSHOT)
    p = sub.add_parser("validate-snapshot", help="Validate a local regional snapshot directory")
    p.add_argument("directory")
    p = sub.add_parser("diff-snapshots", help="Compare two validated local regional snapshots")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--transitions", help="Optional reviewed JSON transitions, never inferred")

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
    p.add_argument("--request-budget", type=float, help="Soft per-request time budget in seconds")
    p.add_argument("--number-mode", choices=["float", "decimal"], default="float",
                   help="Decimal mode retains exact fractions as JSON strings")
    p.add_argument("--kind", choices=["all", "prov", "kab"])
    p.add_argument("--all-pages", action="store_true", help="Validate and emit the complete catalog")
    p.add_argument("--max-pages", type=int)
    p.add_argument("--max-items", type=int)
    p.add_argument("--with-metadata", action="store_true", help="Include data retrieval provenance")
    p.add_argument("--typed-observations", action="store_true", help="Decode and validate observations")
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
                               spreadsheet_safe=not audit and args.spreadsheet_safe,
                               input_number_format=args.input_number_format,
                               output_number_format="machine" if audit else args.output_number_format,
                               max_invalid=args.max_invalid,
                               columns=None if audit else args.columns)
            _output(report.as_dict())
            if audit and report.invalid:
                return 1
        elif args.command == "research":
            if args.rules is not None and len(args.rules) != len(args.columns):
                raise ValueError("Supply one rule for each selected column")
            prepared = research.prepare_csv(
                args.source, method=args.method, columns=args.columns,
                rules=dict(zip(args.columns, args.rules)) if args.rules is not None else None,
                input_number_format=args.input_number_format, group_column=args.group_column,
                group_labels=args.group_labels, missing=args.missing,
                delimiter="\t" if args.delimiter == "tab" else args.delimiter,
                max_rows=args.max_rows, alpha=args.alpha, alternative=args.alternative, mu=args.mu,
            )
            if args.output == "request":
                print(prepared.request_json())
            elif args.output == "manifest":
                print(prepared.manifest_json())
            else:
                _output({"request": prepared.request, "manifest": prepared.manifest})
        elif args.command == "research-verify":
            if args.bundle:
                if args.manifest is not None:
                    raise ValueError("--manifest is only for --request")
                _output(research.verify_bundle(args.source, args.bundle))
            else:
                if args.manifest is None:
                    raise ValueError("--request requires --manifest")
                _output(research.verify_files(args.source, args.request, args.manifest))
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
            _output(reference.dataset_info(args.name, snapshot=args.snapshot))
        elif args.command == "audit-regions":
            region_report = reference.audit_regions()
            _output(region_report)
            return 0 if region_report["valid"] else 1
        elif args.command == "snapshot-manifest":
            _output(reference.snapshot_manifest(snapshot=args.snapshot))
        elif args.command == "validate-snapshot":
            snapshot_report = reference.validate_snapshot(args.directory)
            _output(snapshot_report)
            return 0 if snapshot_report["valid"] else 1
        elif args.command == "diff-snapshots":
            transitions = ()
            if args.transitions:
                with open(args.transitions, encoding="utf-8-sig") as stream:
                    transitions = json.load(stream, object_pairs_hook=_unique)
            _output(reference.diff_snapshots(args.old, args.new, transitions=transitions))
        elif args.command == "bps":
            if args.model == "data" and args.page != 1:
                raise ValueError("--page is not supported by the BPS data endpoint")
            if args.kind is not None and args.model != "domains":
                raise ValueError("--kind applies only to domains")
            if args.all_pages and (args.model == "data" or args.page != 1):
                raise ValueError("--all-pages is for catalogs starting at page 1")
            if not args.all_pages and (args.max_pages is not None or args.max_items is not None):
                raise ValueError("--max-pages and --max-items require --all-pages")
            if args.model != "data" and (args.with_metadata or args.typed_observations):
                raise ValueError("--with-metadata and --typed-observations apply only to data")
            client = bps.BPSClient(lang=args.lang, timeout=args.timeout, retries=args.retries,
                                   max_retry_wait=args.max_retry_wait, number_mode=args.number_mode,
                                   **({"request_budget": args.request_budget} if args.request_budget is not None else {}))
            if args.all_pages:
                max_pages = 100 if args.max_pages is None else args.max_pages
                max_items = 100000 if args.max_items is None else args.max_items
                if args.model == "domains":
                    rows = client.iter_domains(args.kind or "prov", max_pages=max_pages,
                                               max_items=max_items)
                elif args.model == "variables":
                    rows = client.iter_variables(args.domain, max_pages=max_pages, max_items=max_items)
                else:
                    rows = client.iter_periods(args.variable, domain=args.domain, max_pages=max_pages,
                                               max_items=max_items)
                # Materialize only within the explicit bounds; no partial output on failure.
                _output(list(rows))
            elif args.model == "domains":
                if args.kind is None:
                    _output(client.domains(page=args.page))
                else:
                    _output(client.domains(args.kind, page=args.page))
            elif args.model == "variables":
                _output(client.variables(args.domain, page=args.page))
            elif args.model == "periods":
                _output(client.periods(args.variable, domain=args.domain, page=args.page))
            else:
                if args.with_metadata:
                    response = client.data_with_metadata(args.variable, args.period, domain=args.domain)
                    if args.typed_observations:
                        response = {"provenance": response["provenance"],
                                    "observations": bps.observations(response["payload"], typed=True)}
                    _output(response)
                else:
                    payload = client.data(args.variable, args.period, domain=args.domain)
                    _output(bps.observations(payload, typed=True) if args.typed_observations else payload)
            print(bps.ATTRIBUTION, file=sys.stderr)
    except InvalidThresholdError as exc:
        _output(exc.report.as_dict())
        print(f"indodatakit: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, bps.BPSError) as exc:
        print(f"indodatakit: {exc}", file=sys.stderr)
        return 2
    return 0
