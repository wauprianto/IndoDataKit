"""Check the release-side inventory, not the host's development packages."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

spec = spec_from_file_location("runtime_sbom", Path(__file__).resolve().parents[1]
                               / "tools" / "runtime_sbom.py")
assert spec is not None and spec.loader is not None
sbom = module_from_spec(spec)
spec.loader.exec_module(sbom)


class SBOMTests(unittest.TestCase):
    def test_core_and_pandas_profiles(self):
        with TemporaryDirectory() as directory:
            wheel = Path(directory) / "artifact.whl"
            with ZipFile(wheel, "w") as archive:
                archive.writestr("indodatakit-0.2.0.dist-info/METADATA",
                                 "Name: indodatakit\nVersion: 0.2.0\n")
            core = {"indodatakit": "0.2.0", "pip": "25.0"}
            pandas = {**core, "pandas": "2.0.0", "numpy": "1.26.4"}
            minimal = sbom.make_sbom(wheel, "core", core)
            optional = sbom.make_sbom(wheel, "pandas", pandas)
            self.assertEqual(minimal["components"], [])
            self.assertEqual([x["name"] for x in optional["components"]], ["numpy", "pandas"])
            self.assertEqual(optional["metadata"]["component"]["hashes"][0]["content"],
                             sha256(wheel.read_bytes()).hexdigest())
            self.assertEqual(optional, sbom.make_sbom(wheel, "pandas", dict(reversed(list(pandas.items())))))
            with self.assertRaises(ValueError):
                sbom.make_sbom(wheel, "core", pandas)
            with self.assertRaises(ValueError):
                sbom.make_sbom(wheel, "pandas", core)
            with self.assertRaises(ValueError):
                sbom.make_sbom(wheel, "core", {**core, "indodatakit": "0.1.0"})
