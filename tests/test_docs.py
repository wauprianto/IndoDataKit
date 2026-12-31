import ast
from importlib.metadata import metadata, version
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

    def test_release_metadata_and_documentation_match_installed_package(self):
        self.assertEqual(version("indodatakit"), __version__)
        self.assertTrue((ROOT / "docs" / "releases" / f"{__version__}.md").is_file())
        for name in ("README.md", "README.id.md"):
            readme = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(f'indodatakit=={__version__}', readme)
            self.assertIn(f'indodatakit[pandas]=={__version__}', readme)
            self.assertIn(f"--branch v{__version__}", readme)
        # A final-version package must not retain the Beta classifier.
        if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", __version__):
            fields = metadata("indodatakit")
            classifiers = fields.get_all("Classifier") or []
            self.assertIn("Development Status :: 5 - Production/Stable", classifiers)
            self.assertNotIn("Development Status :: 4 - Beta", classifiers)
            urls = fields.get_all("Project-URL") or []
            self.assertIn(
                f"Release notes, https://github.com/wauprianto/IndoDataKit/blob/v{__version__}/docs/releases/{__version__}.md",
                urls,
            )
