"""Read-only audit of a reviewed IndoDataKit snapshot against two pinned official PDFs.
Requires pdftotext. Provide PDFs acquired from government source links and
the package data directory. Never downloads, modifies or certifies a snapshot.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

BPS_SHA = "4617e27e4cbcab19d5470728d5ad129389fbd288cce7f5fc9bd44643203c475c"
DAGRI_SHA = "ac13b5a57358fcec0503429bb06b2d6b4e5572f65fd0162979b87a79863b1de6"
LEVELS = {"provinces": 2, "regencies": 4, "districts": 6, "villages": 10}
EXPECTED = {"provinces": 38, "regencies": 514, "districts": 7285, "villages": 83762}
ROW = re.compile(r"^\s*(\d{2}(?:\.\d{2}(?:\.\d{2}(?:\.\d{4})?)?)?)\s{2,}(.*)$")


def text_from_pdf(path: Path, expected: str) -> str:
    if path.stat().st_size > 100_000_000 or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Unreviewed source PDF or checksum mismatch")
    return subprocess.run(["pdftotext", "-layout", str(path), "-"], check=True, capture_output=True).stdout.decode("utf-8")


def normal(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.casefold())


def bps_normal(s: str) -> str:
    return normal(re.sub(r"^(kota administrasi|kabupaten administrasi|kabupaten|kota)\s+", "", s, flags=re.I))


def parse_bps(s: str):
    by = collections.defaultdict(set)
    pmap = collections.defaultdict(set)
    counts = {}
    for page in s.split("\f"):
        if "JUMLAH WILAYAH KERJA STATISTIK TAHUN 2025 - SEMESTER 2" in page:
            for line in page.splitlines():
                m = re.match(r"^\s*(\d{2})\s+.*?\s{2,}(\d+)\s+(\d+)\s+(\d+)\s+([\d,]+)\s*$", line)
                if m:
                    code, a, b, c, d = m.groups()
                    counts[code] = (int(a)+int(b), int(c), int(d.replace(",", "")))
        if "DAFTAR KODE DAN NAMA DESA/KELURAHAN" not in page:
            continue
        p = re.search(r"Provinsi\s*:\s*\[\s*(\d{2})\s*\]\s*([^\n]+)", page)
        c = re.search(r"\[\s*(\d{4})\s*\]\s*([^\n]+)(?:\n([ \t]+[^\n]+))?", page)
        if not p or not c:
            raise ValueError("Missing BPS page header")
        pc, name = p.group(1), p.group(2).strip()
        if pc == "19":
            if name != "KEPULAUAN BANGKA" or not re.search(r"Kabupaten\s*:\s*BELITUNG", page):
                raise ValueError("Unexpected Bangka Belitung header")
            name += " BELITUNG"
        pmap[pc].add(name)
        rc, name = c.group(1), c.group(2).strip()
        cont = (c.group(3) or "").strip()
        if cont and not cont.startswith("Kode"):
            name += " " + cont
        if rc[:2] != pc:
            raise ValueError("BPS parent mismatch")
        by[rc].add(name)
    if len(counts) != 38 or len(pmap) != 38 or len(by) != 514 or any(len(v) != 1 for v in [*pmap.values(), *by.values()]):
        raise ValueError("BPS header count or label conflict")
    return pmap, by, counts


def parse_dagri(s: str):
    start = s.index("C.a.1) Kabupaten Aceh Selatan Provinsi Aceh")
    end = s.index("D.a. Rekapitulasi Jumlah Pulau Per Provinsi Seluruh Indonesia", start)
    detail = s[start:end]
    summary = s[:s.index("B. Rincian Kode dan Data Wilayah Administrasi Pemerintahan Kabupaten/Kota")]
    whole = collections.defaultdict(set)
    for line in summary.splitlines():
        m = re.match(r"^\s*\d{1,2}\s+(\d{2})\s+(.+?)\s{2,}\d+\s+\d+\s+\d+", line)
        if m:
            whole[m.group(1)].add(m.group(2))
    lines = detail.splitlines()
    for i, line in enumerate(lines):
        m = ROW.match(line)
        if not m:
            continue
        code = m.group(1).replace(".", "")
        if len(code) == 2:
            continue
        body = m.group(2)
        pattern = r"(?:\d+\s+)?([^\s].*?)(?:\s{2,}|$)" if len(code) in (6, 10) else r"([^\s].*?)(?:\s{2,}|$)"
        x = re.match(pattern, body)
        if not x:
            continue
        name = x.group(1).strip()
        col = m.start(2) + x.start(1)
        whole[code].add(name)
        for nxt in lines[i+1:i+3]:
            if ROW.match(nxt):
                break
            y = re.match(r"^(\s*)(\S.*?)(?:\s{2,}|$)", nxt)
            if not y or abs(len(y.group(1))-col) > 3 or not y.group(2)[0].isalpha():
                break
            name += " " + y.group(2).strip()
            whole[code].add(name)
    return whole


def read_data(path: Path, name: str):
    with (path / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def compare(bundle, reference, norm):
    return {
        "bundled": len(bundle), "official": len(reference),
        "bundled_only": sorted(bundle.keys()-reference.keys()),
        "official_only": sorted(reference.keys()-bundle.keys()),
        "label_review": [{"code": k, "bundled": bundle[k], "official_candidates": sorted(reference[k])}
                         for k in sorted(bundle.keys() & reference.keys())
                         if norm(bundle[k]) not in {norm(x) for x in reference[k]}],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bps", type=Path, required=True)
    ap.add_argument("--kemendagri", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    args = ap.parse_args()
    bprov, breg, counts = parse_bps(text_from_pdf(args.bps, BPS_SHA))
    k = parse_dagri(text_from_pdf(args.kemendagri, DAGRI_SHA))
    bundled = {n: {r["id"]: r["name"] for r in read_data(args.data, n)} for n in LEVELS}
    cw = {r["kemendagri"]: r["bps"] for r in read_data(args.data, "crosswalk")}
    dagri = {n: compare(bundled[n], {c: x for c, x in k.items() if len(c) == length}, normal)
             for n, length in LEVELS.items()}
    bps = {n: compare({cw[c]: name for c, name in bundled[n].items()}, ref, bps_normal)
           for n, ref in (("provinces", bprov), ("regencies", breg))}
    bc = [collections.Counter(cw[c[:2]] for c in bundled[n]) for n in ("regencies", "districts", "villages")]
    diff = {n: [{"bps_province": c, "bundled": bc[i][c], "bps": values[i], "delta": values[i]-bc[i][c]}
                for c, values in sorted(counts.items()) if bc[i][c] != values[i]]
            for i, n in enumerate(("regencies", "districts", "villages"))}
    if not all(dagri[n]["bundled"] == EXPECTED[n] == dagri[n]["official"] for n in LEVELS):
        raise ValueError("Unexpected administrative record count")
    if not all(not r["bundled_only"] and not r["official_only"] for r in [*dagri.values(), *bps.values()]):
        raise ValueError("Official code sets differ; inspect input and provenance")
    print(json.dumps({"kemendagri": dagri, "bps_side": bps, "cross_system_count_differences": diff,
                      "limitations": "Code equality is not official crosswalk endorsement or current-data certification. Label candidates require visual review."},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
