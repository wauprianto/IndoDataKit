import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch, call
from urllib.error import HTTPError, URLError
from ssl import SSLCertVerificationError

from indodatakit import bps, reference, region
from indodatakit.cli import main


def response(data=None):
    return io.BytesIO(json.dumps({"status": "OK", "data": data}).encode())


def http_error(code, retry_after=None):
    headers = {} if retry_after is None else {"Retry-After": retry_after}
    return HTTPError("https://example.invalid/secret", code, "secret", headers, io.BytesIO())


class NetworkResilience(unittest.TestCase):
    def client(self, **kwargs):
        client = bps.BPSClient("secret", **kwargs)
        client._opener = Mock()
        return client

    def test_recover_transient_with_bounded_wait(self):
        client = self.client(retries=3, max_retry_wait=4)
        opening = client._opener.open
        opening.side_effect = [http_error(503), http_error(429, "2"),
                               URLError(TimeoutError()), response([1])]
        with patch("indodatakit.bps.time.sleep") as sleep:
            with self.assertRaises(bps.BPSError) as ctx:
                client.variables()
        self.assertTrue(ctx.exception.retryable)
        self.assertEqual(opening.call_count, 3)
        self.assertEqual(sleep.call_args_list, [call(0.5), call(2)])
        opening.reset_mock()
        opening.side_effect = [http_error(503), http_error(429, "2"), response([1])]
        with patch("indodatakit.bps.time.sleep") as sleep:
            self.assertEqual(client.variables()["data"], [1])
        self.assertEqual(sleep.call_args_list, [call(0.5), call(2)])

    def test_retry_budget_and_status(self):
        client = self.client(retries=3, max_retry_wait=3)
        for value in ("30", "999999999999999999999999", "120"):
            client._opener.open.reset_mock()
            client._opener.open.side_effect = http_error(429, value)
            with patch("indodatakit.bps.time.sleep") as sleep:
                with self.assertRaises(bps.BPSError) as ctx:
                    client.domains()
            self.assertEqual(ctx.exception.status_code, 429)
            self.assertTrue(ctx.exception.retryable)
            self.assertNotIn("secret", str(ctx.exception))
            sleep.assert_not_called()
            self.assertEqual(client._opener.open.call_count, 1)

    def test_retry_count_and_no_default_retry(self):
        for retries in (0, 1, 3):
            client = self.client(retries=retries)
            client._opener.open.side_effect = TimeoutError("secret")
            with patch("indodatakit.bps.time.sleep") as sleep:
                with self.assertRaises(bps.BPSError) as ctx:
                    client.domains()
            self.assertEqual(client._opener.open.call_count, retries + 1)
            self.assertEqual(sleep.call_count, retries)
            self.assertNotIn("secret", str(ctx.exception))

    def test_permanent_http_and_tls_not_retried(self):
        for error in (http_error(301), http_error(401), http_error(403), http_error(404),
                      URLError(SSLCertVerificationError("secret")), URLError("secret")):
            client = self.client(retries=3)
            client._opener.open.side_effect = error
            with patch("indodatakit.bps.time.sleep") as sleep:
                with self.assertRaises(bps.BPSError) as ctx:
                    client.variables()
            self.assertFalse(ctx.exception.retryable)
            self.assertNotIn("secret", str(ctx.exception))
            self.assertEqual(client._opener.open.call_count, 1)
            sleep.assert_not_called()

    def test_retry_after_http_date(self):
        from datetime import datetime, timezone, timedelta
        from email.utils import format_datetime
        past = format_datetime(datetime.now(timezone.utc) - timedelta(seconds=60))
        future = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=90))
        self.assertEqual(bps._retry_after(past), 0)
        self.assertGreater(bps._retry_after(future), 60)
        self.assertIsNone(bps._retry_after("invalid"))

    def test_json_invalid_duplicate_and_nonfinite(self):
        for raw in (b'{"status":"OK","data":{"a":1,"a":2}}',
                    b'{"status":"OK","data":NaN}',
                    b'{"status":"OK","data":1e999}', b'not-json'):
            client = self.client(retries=3)
            client._opener.open.return_value = io.BytesIO(raw)
            with self.assertRaises(bps.BPSError) as ctx:
                client.domains()
            self.assertFalse(ctx.exception.retryable)
            self.assertEqual(client._opener.open.call_count, 1)

    def test_configuration_validation(self):
        for kw in ({"retries": True}, {"retries": -1}, {"retries": 4},
                   {"max_retry_wait": float("nan")}, {"max_retry_wait": 61},
                   {"timeout": True}, {"timeout": 121}, {"timeout": 10 ** 999}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                bps.BPSClient("secret", **kw)

    def test_streaming_observations(self):
        payload = {"var": [{"val": 15}], "vervar": [{"val": "01"}],
                   "turvar": [{"val": 0}], "tahun": [{"val": 123}],
                   "turtahun": [{"val": 0}],
                   "datacontent": {"011501230": 0, "unknown": 2}}
        iterator = bps.iter_observations(payload)
        self.assertEqual(next(iterator)["value"], 0)
        with self.assertRaises(bps.BPSError):
            next(iterator)
        with self.assertRaises(bps.BPSError):
            bps.observations(payload)
        self.assertEqual(list(bps.iter_observations({"datacontent": {}})), [])


class ReferenceBeta(unittest.TestCase):
    def test_snapshot_and_coverage(self):
        a = reference.audit_regions()
        self.assertTrue(a["valid"], a["issues"])
        self.assertEqual(a["total_regions"], 91599)
        self.assertEqual(a["crosswalk"]["expected_mappings"], 552)
        self.assertEqual(a["crosswalk"]["missing_mappings"], 0)
        self.assertEqual(a["levels"]["villages"]["ambiguous_name_groups"], 16)
        info = reference.dataset_info("crosswalk")
        self.assertFalse(info["official"])
        self.assertEqual(info["supported_levels"], ["province", "regency"])
        info["sources"].clear()
        self.assertEqual(len(reference.dataset_info("crosswalk")["sources"]), 5)
        self.assertEqual(len(reference.dataset_info("crosswalk", snapshot=reference.HISTORICAL_SNAPSHOT)["sources"]), 3)
        self.assertEqual(reference.dataset_info("villages")["rows"], 83762)
        self.assertEqual(reference.dataset_info("sample")["vintage"], "synthetic")
        self.assertEqual(reference.dataset_info("holidays")["rows"], 51)
        with self.assertRaises(ValueError):
            reference.dataset_info("../private")

    def test_independent_bps_reference_spot_checks(self):
        # BPS SIRUSA public variable classification d4636499…
        # Compared 2026-12-30; names normalized only for administrative prefixes.
        for code, name in (("3171", "Jakarta Selatan"), ("3173", "Jakarta Pusat"),
                           ("3175", "Jakarta Utara"), ("3674", "Tangerang Selatan"),
                           ("3273", "Bandung")):
            item = region.by_code(code, system="bps")
            self.assertTrue(item.name.endswith(name))
            self.assertEqual(item.level, "regency")

    def test_corruption_detected_without_guessing(self):
        actual_rows = reference.rows

        def corrupt(name):
            for index, row in enumerate(actual_rows(name)):
                if index == 0 and name == "districts":
                    yield {**row, "regency_id": "9999"}
                elif index == 0 and name == "crosswalk":
                    yield {**row, "bps": "XX"}
                else:
                    yield row

        with patch("indodatakit.reference.rows", side_effect=corrupt):
            report = reference.audit_regions()
        self.assertFalse(report["valid"])
        self.assertEqual(report["issues"]["districts.invalid_parent"], 1)
        self.assertEqual(report["issues"]["crosswalk.invalid_pair"], 1)
        self.assertEqual(report["issues"]["crosswalk.missing_pairs"], 1)

    def test_structural_audit_detects_duplicates_invalid_ids_and_parents(self):
        fake = {
            "provinces": [{"id": "31", "name": "Jakarta"}, {"id": "32", "name": "Jabar"}],
            "regencies": [{"id": "3174", "name": "Selatan", "province_id": "31"},
                          {"id": "3174", "name": "Selatan", "province_id": "31"},
                          {"id": "3201", "name": "", "province_id": "32"},
                          {"id": "XXX1", "name": "Bad", "province_id": "31"}],
            "districts": [{"id": "317401", "name": "Demo", "regency_id": "3201"}],
            "villages": [],
            "crosswalk": [{"kemendagri": "31", "bps": "31"},
                          {"kemendagri": "32", "bps": "32"},
                          {"kemendagri": "3174", "bps": "3271"},
                          {"kemendagri": "3174", "bps": "3271"}],
        }
        with patch("indodatakit.reference.rows", side_effect=lambda name: iter(fake[name])):
            report = reference.audit_regions()
        for issue in ("regencies.duplicate_code", "regencies.invalid_code",
                      "regencies.invalid_name", "districts.invalid_parent",
                      "crosswalk.duplicate_pair", "crosswalk.parent_mismatch",
                      "crosswalk.missing_pairs", "crosswalk.row_count"):
            self.assertGreater(report["issues"][issue], 0)
        self.assertFalse(report["valid"])

    def test_checksum_disagreement_is_not_accepted(self):
        with patch("indodatakit.reference.sha256") as digest:
            digest.return_value.hexdigest.return_value = "incorrect"
            report = reference.audit_regions()
        self.assertFalse(report["valid"])
        self.assertEqual(report["issues"]["villages.checksum"], 1)

    def test_children_cache_preserves_order_and_isolation(self):
        parent = region.by_code("327301", system="kemendagri")
        before = region.children(parent)
        self.assertTrue(before)
        original = before[:]
        before.clear()
        self.assertEqual(region.children(parent), original)
        self.assertTrue(all(child.parent_id == parent.kemendagri for child in original))

    def test_cli_audit_and_metadata(self):
        for argv, key, value in (
            (["dataset-info", "provinces"], "rows", 38),
            (["audit-regions"], "total_regions", 91599),
        ):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = main(argv)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out.getvalue())[key], value)
            self.assertEqual(err.getvalue(), "")

    def test_cli_failed_audit_exit(self):
        with patch("indodatakit.cli.reference.audit_regions", return_value={"valid": False}):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["audit-regions"]), 1)
