from pathlib import Path
import json
import unittest

from tools.api_contract import assert_compatible, capture

ROOT = Path(__file__).resolve().parents[1]


class StableContractTests(unittest.TestCase):
    def test_release_compatibility(self):
        current = capture()
        for name in ("0.2.0", "0.3.0b1", "1.0.0rc1", "1.0.0", "1.0.1"):
            with self.subTest(release=name):
                baseline = json.loads((ROOT / "tests" / "contracts" / f"{name}.json").read_text(encoding="utf-8"))
                assert_compatible(baseline, current)
        self.assertIn("research-verify", current["cli"])

    def test_appended_optional_keyword_only_parameter(self):
        baseline = capture()
        name = "research.prepare_csv"
        current = capture()
        current["callables"][name].append(["new", "KEYWORD_ONLY", "None"])
        assert_compatible(baseline, current)
        for addition in (["new", "KEYWORD_ONLY", None],
                         ["new", "POSITIONAL_OR_KEYWORD", "None"]):
            current = capture()
            current["callables"][name].append(addition)
            with self.assertRaisesRegex(AssertionError, name):
                assert_compatible(baseline, current)

    def test_negative_contract_check(self):
        baseline = capture()
        current = capture()
        del current["callables"]["region.by_code"]
        with self.assertRaisesRegex(AssertionError, "region.by_code"):
            assert_compatible(baseline, current)
