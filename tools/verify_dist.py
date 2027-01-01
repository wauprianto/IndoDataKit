"""Check the built distributions against the reviewed checkout (build Python >=3.11)."""

import argparse
import re
import tarfile
import tomllib
from email.parser import BytesParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import verify_data

ROOT = Path(__file__).resolve().parents[1]
NOTICES = {
    "licenses/DATASET-WILAYAH.txt": "4d71adae1be4777090ed6e83d6dd8e99b4c1e37787874311e71775a70018744a",
    "licenses/WILAYAH.txt": "bd2e18e40a01567ce518c9b866041ad212838dd51df3596e0b97425b52e3fdcb",
}
LICENSES = {"LICENSE", "DATA_SOURCES.md", *NOTICES}


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def metadata(raw, version):
    fields = BytesParser().parsebytes(raw)
    require(fields["Description-Content-Type"] == "text/markdown", "Expected Markdown description")
    description = fields.get_payload(decode=True).decode("utf-8")
    require(description == (ROOT / "README.md").read_text(encoding="utf-8"), "Description differs from reviewed README")
    for key, value in {
        "Name": "indodatakit",
        "Version": version,
        "License-Expression": "MIT",
        "Requires-Python": ">=3.10",
    }.items():
        require(fields[key] == value, f"Unexpected {key}: {fields[key]}")
    require(
        set(fields.get_all("License-File", [])) == LICENSES,
        "Check License-File headers",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Require the exact release tag, e.g. v0.1.0")
    args = parser.parse_args()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    version = project["version"]
    require(project["name"] == "indodatakit", "Unexpected distribution name")
    require(
        re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:(?:b|rc)[1-9][0-9]*)?", version), "Expected a stable, beta or release-candidate version"
    )
    if args.tag is not None:
        require(args.tag == f"v{version}", f"Expected tag v{version}")
    verify_data.main()
    for path, expected in NOTICES.items():
        require(
            sha256((ROOT / path).read_bytes()).hexdigest() == expected,
            f"Review notice {path}",
        )

    dist = ROOT / "dist"
    stem = f"indodatakit-{version}"
    whl = dist / f"{stem}-py3-none-any.whl"
    src = dist / f"{stem}.tar.gz"
    require(
        set(dist.iterdir()) == {whl, src}, "Expected exactly one wheel and one sdist"
    )
    package = ROOT / "src" / "indodatakit"
    paths = {p.relative_to(ROOT / "src").as_posix() for p in package.rglob("*.py")}
    paths.add("indodatakit/py.typed")
    paths.update(f"indodatakit/data/{name}.csv" for name in verify_data.HASHES)
    info = f"{stem}.dist-info"
    with ZipFile(whl) as wheel, tarfile.open(src, "r:gz") as archive:

        def source(path):
            return archive.extractfile(f"{stem}/{path}").read()

        metadata(wheel.read(f"{info}/METADATA"), version)
        metadata(source("PKG-INFO"), version)
        packaged = [p for p in wheel.namelist() if not p.startswith(f"{info}/")]
        require(
            sorted(packaged) == sorted(paths), "Wheel package files differ from source"
        )
        for path in sorted(paths):
            require(
                wheel.read(path)
                == source(f"src/{path}")
                == (ROOT / "src" / path).read_bytes(),
                f"Package content mismatch: {path}",
            )
        for path in sorted(LICENSES):
            require(
                wheel.read(f"{info}/licenses/{path}")
                == source(path)
                == (ROOT / path).read_bytes(),
                f"Notice mismatch: {path}",
            )
        for path in (
            "README.md",
            "README.id.md",
            "pyproject.toml",
            "tools/verify_data.py",
            "tools/verify_dist.py",
            "tools/benchmark.py",
            "tools/audit_official_regions.py",
            "tools/bps_live_smoke.py",
            "examples/region_join_audit.py",
            "examples/research_region_case.py",
            "tools/benchmark_research.py",
            "docs/research.en.md",
            "docs/research.id.md",
            "tests/test_v03_research.py",
            "tests/test_v1_replay.py",
            "tests/test_v1_contract.py",
            "tests/contracts/0.2.0.json",
            "tests/contracts/0.3.0b1.json",
            "tests/contracts/1.0.0rc1.json",
            "tests/contracts/1.0.0.json",
            "tests/contracts/1.0.1.json",
            "tests/contracts/1.1.0.json",
            "tests/fixtures/research/source.csv",
            "tests/fixtures/research/bundle-1.0.0.json",
            "tests/fixtures/research/bundle-1.0.1.json",
            "tools/api_contract.py",
            "docs/compatibility.md",
            f"docs/releases/{version}.md",
        ):
            require(
                source(path) == (ROOT / path).read_bytes(), f"Source mismatch: {path}"
            )
    print(
        f"{stem}: wheel and sdist OK ({len(paths)} package files, {len(LICENSES)} notices)"
    )


if __name__ == "__main__":
    main()
