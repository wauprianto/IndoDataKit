"""Deterministic CycloneDX inventory of a freshly tested wheel environment.

Run using the Python interpreter of the clean runtime environment, before
installing any developer tools. The resulting sidecar is release evidence,
not a file to upload to PyPI. This lists the resolved runtime distributions;
it does not assert hashes for external dependencies or an inferred graph.
"""
from __future__ import annotations

import argparse
from email.parser import BytesParser
from hashlib import sha256
from importlib.metadata import distributions
import json
from pathlib import Path
import platform
import re
from urllib.parse import quote
from zipfile import ZipFile


_BOOTSTRAP = {"pip", "setuptools", "wheel"}


def _normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _purl(name: str, version: str) -> str:
    return f"pkg:pypi/{quote(name, safe='-')}@{quote(version, safe='.-')}"


def _component(name: str, version: str) -> dict:
    ref = _purl(name, version)
    return {"type": "library", "name": name, "version": version, "purl": ref,
            "bom-ref": ref}


def inventory() -> dict[str, str]:
    result = {}
    for dist in distributions():
        name = _normalize(dist.metadata["Name"])
        if name in result:
            raise ValueError(f"Duplicate distribution in runtime: {name}")
        result[name] = dist.version
    return result


def make_sbom(wheel: Path, profile: str, installed: dict[str, str]) -> dict:
    if profile not in {"core", "pandas"}:
        raise ValueError("Unknown runtime profile")
    with ZipFile(wheel) as archive:
        paths = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        if len(paths) != 1:
            raise ValueError("Wheel must contain exactly one METADATA file")
        metadata = BytesParser().parsebytes(archive.read(paths[0]))
    if _normalize(metadata["Name"]) != "indodatakit":
        raise ValueError("Expected an IndoDataKit wheel")
    version = metadata["Version"]
    dependencies = {n: v for n, v in installed.items()
                    if n not in _BOOTSTRAP and n != "indodatakit"}
    if installed.get("indodatakit") != version:
        raise ValueError("Installed IndoDataKit version differs from wheel")
    if profile == "core" and dependencies:
        raise ValueError("Unexpected third-party package in core runtime")
    if profile == "pandas" and "pandas" not in dependencies:
        raise ValueError("pandas is absent from the optional runtime")
    root = _component("indodatakit", version)
    root["hashes"] = [{"alg": "SHA-256", "content": sha256(wheel.read_bytes()).hexdigest()}]
    return {
        "$schema": "http://cyclonedx.org/schema/bom-1.5.schema.json",
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": root,
            "properties": [
                {"name": "indodatakit:profile", "value": profile},
                {"name": "indodatakit:inventory", "value": "installed non-bootstrap distributions"},
                {"name": "python:version", "value": platform.python_version()},
                {"name": "platform:system", "value": platform.system()},
                {"name": "platform:machine", "value": platform.machine()},
            ],
        },
        "components": [_component(name, dependencies[name]) for name in sorted(dependencies)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--profile", choices=("core", "pandas"), required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    sbom = make_sbom(args.wheel, args.profile, inventory())
    # Explicit UTF-8 and LF, no random serial number or generation timestamp.
    # The same wheel and installed environment produce identical bytes.
    args.output.write_bytes((json.dumps(sbom, sort_keys=True, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
