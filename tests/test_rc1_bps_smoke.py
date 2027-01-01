"""Exercise the protected workflow's Python entry point entirely offline."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import io
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from indodatakit import __version__
from indodatakit.bps import ATTRIBUTION, DOCUMENTATION_URL, TERMS_URL, BPSClient

spec = spec_from_file_location("bps_live_smoke", Path(__file__).resolve().parents[1]
                               / "tools" / "bps_live_smoke.py")
assert spec is not None and spec.loader is not None
smoke = module_from_spec(spec)
spec.loader.exec_module(smoke)


TOKEN = "fictional-token-never-use-live"
BODY_MARKER = "synthetic-body-never-print"


def response(body):
    return io.BytesIO(json.dumps({"status": "OK", **body}).encode())


def catalog(page, pages, key, values, total):
    return response({"data": [{"page": page, "pages": pages, "count": len(values),
                               "total": total, "per_page": 2},
                              [{key: value, "label": BODY_MARKER} for value in values]]})


def table(value='0.100000000000000000001'):
    # Keep fractional tokens in the original JSON bytes so the test exercises
    # Decimal parsing in BPSClient, not an already-converted mock payload.
    data = {
        "var": [{"val": 15, "label": BODY_MARKER}],
        "vervar": [{"val": i, "label": BODY_MARKER} for i in range(1, 5)],
        "turvar": [{"val": 0, "label": BODY_MARKER}],
        "tahun": [{"val": 100, "label": BODY_MARKER}],
        "turtahun": [{"val": 0, "label": BODY_MARKER}],
    }
    prefix = json.dumps({"status": "OK", **data})[:-1]
    raw = (prefix + ',"datacontent":{"11501000":' + value
           + ',"21501000":9007199254740993,"31501000":"-","41501000":null}}')
    return io.BytesIO(raw.encode())


def fixtures():
    # Maximum successful case: 3 domain + 1 variable + 3 period + 1 table.
    return [
        catalog(1, 3, "domain_id", ["1100", "1200"], 5),
        catalog(2, 3, "domain_id", ["1300", "1400"], 5),
        catalog(3, 3, "domain_id", ["1500"], 5),
        # Two variable records let the complete first page be validated, but
        # many declared pages demonstrate the smoke never harvests it.
        catalog(1, 500, "var_id", [15, 16], 1000),
        catalog(1, 3, "th_id", [101, 102], 5),
        catalog(2, 3, "th_id", [103, 100], 5),
        catalog(3, 3, "th_id", [104], 5),
        table(),
    ]


class ProtectedLiveSmoke(unittest.TestCase):
    def invoke(self, responses, secret=TOKEN):
        def client_factory(*args, **kwargs):
            client = BPSClient(*args, **kwargs)
            client._opener = Mock()
            client._opener.open = opener
            return client

        opener = Mock(side_effect=responses)
        with patch.dict("os.environ", {"BPS_API_KEY": secret}, clear=True), patch.object(
            smoke, "BPSClient", side_effect=client_factory
        ) as factory, redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            code = smoke.main()
        text = stdout.getvalue() + stderr.getvalue()
        self.assertNotIn(TOKEN, text)
        self.assertNotIn(BODY_MARKER, text)
        self.assertNotIn("/key/", text)
        self.assertNotIn("Traceback", text)
        return code, text, opener, factory

    def test_pagination_decimal_typed_and_provenance_end_to_end(self):
        code, text, opener, factory = self.invoke(fixtures())
        self.assertEqual(code, 0, text)
        factory.assert_called_once_with(lang="ind", timeout=20, retries=0, number_mode="decimal")
        self.assertEqual(opener.call_count, smoke.MAX_REQUESTS)
        urls = [call.args[0].full_url for call in opener.call_args_list]
        self.assertTrue(all(call.kwargs["timeout"] == 20 for call in opener.call_args_list))
        self.assertTrue(urls[0].endswith("page=1"))
        self.assertTrue(urls[2].endswith("page=3"))
        self.assertEqual(sum("/list/model/var/" in u for u in urls), 1)
        self.assertTrue(urls[6].endswith("page=3"))
        self.assertIn("/var/15/th/100/key/", urls[7])
        self.assertIn("PASS domains: 5 IDs; complete bounded catalog", text)
        self.assertIn("PASS periods: 5 IDs; complete bounded catalog", text)
        self.assertIn("PASS provenance", text)
        self.assertIn("PASS typed observations: 4; number=2, text=1, null=1", text)
        self.assertIn("PASS Decimal mode: 1 fractional/exponent JSON number(s)", text)
        self.assertIn("BPS LIVE SMOKE: PASS", text)
        self.assertNotIn("NOTE: no fractional", text)

    def test_receives_precise_values_and_raw_body_digest(self):
        replies = fixtures()
        digest = sha256(replies[-1].getvalue()).hexdigest()
        with patch.object(smoke, "verify_provenance", wraps=smoke.verify_provenance) as provenance, patch.object(
            smoke, "verify_observations", wraps=smoke.verify_observations
        ) as observations:
            code, text, _, _ = self.invoke(replies)
        self.assertEqual(code, 0, text)
        self.assertEqual(provenance.call_args.args[0]["response_sha256"], digest)
        body = observations.call_args.args[0]["datacontent"]
        self.assertIs(type(body["11501000"]), Decimal)
        self.assertEqual(body["11501000"], Decimal("0.100000000000000000001"))
        self.assertIs(type(body["21501000"]), int)
        self.assertEqual(body["21501000"], 9007199254740993)
        self.assertEqual(body["31501000"], "-")
        self.assertIsNone(body["41501000"])

    def test_integral_or_text_only_table_does_not_claim_live_fractional_evidence(self):
        replies = fixtures()
        replies[-1] = table("0")
        code, text, _, _ = self.invoke(replies)
        self.assertEqual(code, 0)
        self.assertIn("NOTE: no fractional/exponent JSON numbers returned", text)

    def test_declared_page_budget_fails_before_consuming_next_page(self):
        replies = fixtures()
        replies[0] = catalog(1, smoke.CATALOG_PAGES + 1, "domain_id", ["1100"], 8)
        code, text, opener, _ = self.invoke(replies)
        self.assertEqual(code, 1)
        self.assertIn("page limit exceeded", text)
        self.assertNotIn("BPS LIVE SMOKE: PASS", text)
        self.assertEqual(opener.call_count, 1)

    def test_page_duplicates_fail_without_partial_pass(self):
        replies = fixtures()
        replies[5] = catalog(2, 3, "th_id", [101, 100], 5)
        code, text, opener, _ = self.invoke(replies)
        self.assertEqual(code, 1)
        self.assertIn("Duplicate BPS period identifier", text)
        self.assertNotIn("PASS periods", text)
        self.assertLess(opener.call_count, smoke.MAX_REQUESTS)

    def test_malformed_variable_first_page_is_not_accepted(self):
        replies = fixtures()
        replies[3] = catalog(1, 500, "var_id", [15, "0015"], 1000)
        code, text, opener, _ = self.invoke(replies)
        self.assertEqual(code, 1)
        self.assertIn("Duplicate BPS variable identifier", text)
        self.assertNotIn("PASS variables", text)
        self.assertEqual(opener.call_count, 4)

    def test_invalid_typed_value_fails_without_echoing_body(self):
        replies = fixtures()
        replies[-1] = table(json.dumps({"value": TOKEN, "marker": BODY_MARKER}))
        code, text, _, _ = self.invoke(replies)
        self.assertEqual(code, 1)
        self.assertIn("FAIL at typed observations / Decimal mode", text)
        self.assertNotIn("BPS LIVE SMOKE: PASS", text)

    def test_no_retries_and_only_numeric_http_status_reported(self):
        error = HTTPError("https://example.invalid/key/" + TOKEN, 429,
                          BODY_MARKER, {"Retry-After": "1"}, io.BytesIO(TOKEN.encode()))
        code, text, opener, _ = self.invoke([error])
        self.assertEqual(code, 1)
        self.assertEqual(opener.call_count, 1)
        self.assertIn("BPS HTTP 429", text)

    def test_missing_secret_has_no_network_calls(self):
        code, text, opener, factory = self.invoke([], secret="")
        self.assertEqual(code, 1)
        self.assertIn("FAIL at initialization", text)
        opener.assert_not_called()
        factory.assert_not_called()

    def test_unexpected_exception_suppresses_sensitive_details(self):
        code, text, opener, _ = self.invoke([RuntimeError(TOKEN + BODY_MARKER)])
        self.assertEqual(code, 1)
        self.assertIn("validation failed (details suppressed)", text)
        opener.assert_called_once()

    def test_provenance_checks_exact_shape_and_key_free_locator(self):
        expected = {
            "provider": "Badan Pusat Statistik (BPS)", "api_version": "v1",
            "indodatakit_version": __version__, "attribution": ATTRIBUTION,
            "terms_url": TERMS_URL, "documentation_url": DOCUMENTATION_URL,
            "endpoint": "https://webapi.bps.go.id/v1/api/list/model/data/domain/0000/var/15/th/100",
            "domain": "0000", "variable": "15", "period": "100", "language": "ind",
            "number_mode": "decimal", "float_roundtrip_loss_count": 0, "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "response_sha256": sha256(b"synthetic").hexdigest(),
        }
        smoke.verify_provenance(expected, "15", "100")
        for update in (
            {"endpoint": expected["endpoint"] + "/key/" + TOKEN},
            {"extra": TOKEN}, {"response_sha256": "invalid"},
            {"retrieved_at": "2000-01-01T00:00:00"},
            {"number_mode": "float"}, {"float_roundtrip_loss_count": 1},
            {"float_roundtrip_loss_count": False},
        ):
            with self.subTest(update=update), self.assertRaises(ValueError):
                smoke.verify_provenance({**expected, **update}, "15", "100")

    def test_workflow_has_hard_timeout_and_protected_main_only_entry_point(self):
        workflow = (Path(__file__).resolve().parents[1]
                    / ".github" / "workflows" / "bps-live-check.yml")
        # The sdist intentionally excludes GitHub workflow files.
        if not workflow.exists():
            self.skipTest("workflow not present outside Git checkout")
        content = workflow.read_text(encoding="utf-8")
        self.assertIn("if: github.repository == 'wauprianto/IndoDataKit' && github.ref == 'refs/heads/main'", content)
        self.assertIn("environment: bps-live", content)
        self.assertIn("permissions:\n  contents: read", content)
        self.assertIn("persist-credentials: false", content)
        self.assertIn("timeout --kill-after=5s 180s python tools/bps_live_smoke.py", content)


if __name__ == "__main__":
    unittest.main()
