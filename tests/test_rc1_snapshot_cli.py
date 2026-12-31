"""CLI selector for reproducible r1 vs r2 regional metadata."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import unittest

from indodatakit import cli, reference


class SnapshotSelector(unittest.TestCase):
    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = cli.main(list(args))
        return status, stdout.getvalue(), stderr.getvalue()

    def test_legacy_metadata_explicit(self):
        code, output, _ = self.invoke("dataset-info", "villages", "--snapshot", reference.HISTORICAL_SNAPSHOT)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output), reference.dataset_info("villages", snapshot=reference.HISTORICAL_SNAPSHOT))
        code, output, _ = self.invoke("dataset-info", "villages")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output), reference.dataset_info("villages", snapshot=reference.SNAPSHOT))

    def test_manifest_selector(self):
        for snapshot in (reference.SNAPSHOT, reference.HISTORICAL_SNAPSHOT):
            code, output, _ = self.invoke("snapshot-manifest", "--snapshot", snapshot)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output), reference.snapshot_manifest(snapshot=snapshot))

    def test_historical_correction_ledger_rejected(self):
        code, _, _ = self.invoke("dataset-info", "village_label_corrections", "--snapshot", reference.HISTORICAL_SNAPSHOT)
        self.assertNotEqual(code, 0)
