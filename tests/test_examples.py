from contextlib import redirect_stdout
import io
from importlib.util import find_spec
from pathlib import Path
import runpy
import unittest

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class Examples(unittest.TestCase):
    def example(self, name):
        output = io.StringIO()
        with redirect_stdout(output):
            runpy.run_path(str(EXAMPLES / name), run_name="__main__")
        return output.getvalue()

    def test_survey(self):
        output = self.example("clean_survey.py")
        self.assertIn("Kota Bandung 3273", output)
        self.assertNotIn("contoh1@", output)

    def test_decoder(self):
        self.assertIn("Banten 2025 0", self.example("bps_offline.py"))

    def test_real_region_join(self):
        import json
        output = json.loads(self.example("region_join_audit.py"))
        self.assertEqual(output["mapping_count"], 552)
        self.assertEqual(output["different_codes"], 205)
        self.assertEqual(output["wrong_region_if_joining_existing_same_literal"], 174)

    @unittest.skipUnless(find_spec("pandas"), "optional pandas integration")
    def test_dataframe(self):
        self.assertIn("Jawa Barat", self.example("pandas_survey.py"))
