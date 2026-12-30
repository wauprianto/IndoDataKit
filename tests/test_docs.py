import ast
from pathlib import Path
import re
import unittest

from indodatakit import __version__, clean

ROOT = Path(__file__).resolve().parents[1]


class DocumentationTests(unittest.TestCase):
    def test_same_executable_examples(self):
        for base, translated in (("README.md", "README.id.md"), ("docs/guide.en.md", "docs/guide.id.md")):
            a = (ROOT / base).read_text(encoding="utf-8")
            b = (ROOT / translated).read_text(encoding="utf-8")
            snippets = r"```(?:python|bash)\n(.*?)\n```"
            self.assertEqual(re.findall(snippets, a, re.S), re.findall(snippets, b, re.S))
            for code in re.findall(r"```python\n(.*?)\n```", a, re.S):
                ast.parse(code)

    def test_every_rule_documented(self):
        for name in ("guide.en.md", "guide.id.md"):
            guide = (ROOT / "docs" / name).read_text(encoding="utf-8")
            for rule in clean.RULES:
                self.assertIn(f"| `{rule}` |", guide)

    def test_version(self):
        self.assertIn(f'version = "{__version__}"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
