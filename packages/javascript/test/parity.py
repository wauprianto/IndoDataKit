"""Compare Node with the reference Python checkout using only local samples."""

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from indodatakit.region import by_code, convert_code
from indodatakit.text import clean_text
from indodatakit.currency import parse_number, parse_rupiah
from indodatakit.dates import parse_date

cases = []


def add(method, arguments, answer):
    cases.append([method, arguments, answer])


for method, reference, values in (
    ("cleanText", clean_text, [" Jakarta\tSelatan ", "\ufeff00\u200b1", "Cafe\u0301", ""]),
    ("parseDate", parse_date, [
        "Sabtu, 2 Januari 2027", "Jum'at, 17 Agt 1945", "1-ags-2000", "01 Sept. 2020",
        "1 nopember 2025", "2 pebruari 2021", "2024-02-29", "1/12/0099", "29/02/1900",
        "31/04/2025", "1-01/1990", "Sabtu, 2025-01-01", "0000-01-01", "30 Feb 2028",
    ]),
    ("parseNumber", parse_number, [
        "0", "-000,01", "+1.200", "1.000,000", "1234567890123456789,50", "1.23", "3e8", "1_000",
    ]),
    ("parseRupiah", parse_rupiah, [
        "Rp 2.500,-", "IDR -3.000", "(Rp 0,001 jt)", "-Rp. 001", "1000", "1,5,-", "-Rp +2",
        "(+1)", "1,2 triliun,-", "IDR 1,0000001 juta", "Rp 9.007.199.254.740.993,40", "1.00",
        *[f"{n} {s}" for s in ("rb", "ribu", "jt", "juta", "miliar", "milyar", "triliun")
          for n in ("0", "-1,5", "0,00000000000001", "123.456.789.012.345.678.901.234.567.890")],
    ]),
):
    for value in values:
        try:
            result = reference(value)
            expected = format(result, "f") if method.startswith(("parseR", "parseN")) else str(result)
        except ValueError:
            expected = None
        add(method, [value], expected)

with (ROOT / "src/indodatakit/data/crosswalk.csv").open(encoding="utf-8", newline="") as stream:
    pairs = list(csv.DictReader(stream))
assert len(pairs) == 552
for pair in pairs:
    for source, target in (("bps", "kemendagri"), ("kemendagri", "bps")):
        code = pair[source]
        region = by_code(code, system=source)
        add("byCode", [code, source], {
            "name": region.name, "level": region.level, "kemendagri": region.kemendagri,
            "bps": region.bps, "parentId": region.parent_id,
        })
        add("convertCode", [code, source, target], convert_code(code, source=source, target=target))

script = """
import fs from "node:fs";
import * as sdk from "@wauprianto/indodatakit";
const cases = JSON.parse(fs.readFileSync(0, "utf8"));
const results = cases.map(([name, args]) => {
  try { return sdk[name](...args); }
  catch (e) { if (e instanceof RangeError) return null; throw e; }
});
process.stdout.write(JSON.stringify(results));
"""
actual = json.loads(subprocess.check_output(
    ["node", "--input-type=module", "-e", script],
    input=json.dumps([[method, args] for method, args, _ in cases]).encode(),
    cwd=Path(__file__).resolve().parent,
))
for (method, args, expected), got in zip(cases, actual, strict=True):
    assert got == expected, (method, args, expected, got)
print(f"{len(cases)} comparisons passed, including {len(pairs)} region pairs in both directions")
