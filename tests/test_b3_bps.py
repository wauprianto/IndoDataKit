"""Reliability regressions use synthetic HTTP bodies; no credentials/network."""

import io
import json
import unittest
import warnings
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from indodatakit import __version__, bps


def response(**body):
    return io.BytesIO(json.dumps({"status": "OK", **body}).encode())


def page(number, pages, items, **metadata):
    return response(data=[{"page": number, "pages": pages, **metadata}, items])


def table(values):
    return {
        "var": [{"val": 15, "label": "Example", "unit": "unit A"}],
        "vervar": [{"val": i, "label": f"Region {i}"} for i in range(1, len(values) + 1)],
        "turvar": [{"val": 0, "label": "Total"}],
        "tahun": [{"val": 123, "label": "2023"}],
        "turtahun": [{"val": 0, "label": "Annual"}],
        "datacontent": {f"{i}1501230": value for i, value in enumerate(values, 1)},
    }


class PrecisionAndProvenance(unittest.TestCase):
    def client(self, **kw):
        result = bps.BPSClient("fictional-secret-bps", **kw)
        result._opener = Mock()
        return result

    def test_exact_parse_without_float_conversion(self):
        body = (b'{"status":"OK","data":[9007199254740993.0,'
                b'0.100000000000000000001,1e-999,1.2300,9007199254740993,"1.20",null]}')
        client = self.client(number_mode="decimal")
        client._opener.open.return_value = io.BytesIO(body)
        values = client.variables()["data"]
        self.assertEqual(values, [
            Decimal("9007199254740993.0"), Decimal("0.100000000000000000001"),
            Decimal("1e-999"), Decimal("1.2300"), 9007199254740993, "1.20", None,
        ])
        self.assertIs(type(values[0]), Decimal)
        self.assertEqual(values[3].as_tuple().exponent, -4)
        self.assertIs(type(values[4]), int)
        self.assertIs(type(values[5]), str)

    def test_default_preserves_legacy_json_types(self):
        for client in (self.client(), self.client(number_mode="float")):
            client._opener.open.return_value = io.BytesIO(
                b'{"status":"OK","data":[1.5,9007199254740993,1e-999,"1.20"]}'
            )
            with self.assertWarns(bps.BPSPrecisionWarning):
                result = client.variables()["data"]
            self.assertIs(type(result[0]), float)
            self.assertIs(type(result[1]), int)
            self.assertEqual(result[2], 0.0)
            self.assertEqual(result[3], "1.20")

    def test_float_loss_warning_once_and_provenance(self):
        raw = (b'{"status":"OK","data":[0.1,1.25,1e-400,-1e-400,'
               b'9007199254740993.0,9007199254740993,0.100000000000000000001]}')
        client = self.client()
        client._opener.open.return_value = io.BytesIO(raw)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", bps.BPSPrecisionWarning)
            result = client.data_with_metadata(15, 123)
        self.assertEqual(len(caught), 1)
        self.assertIs(caught[0].category, bps.BPSPrecisionWarning)
        self.assertNotIn("9007199254740993", str(caught[0].message))
        self.assertEqual(result["provenance"]["float_roundtrip_loss_count"], 4)
        self.assertEqual(result["payload"]["data"][2:4], [0.0, -0.0])
        self.assertEqual(result["payload"]["data"][5], 9007199254740993)
        client = self.client(number_mode="decimal")
        client._opener.open.return_value = io.BytesIO(raw)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", bps.BPSPrecisionWarning)
            result = client.data_with_metadata(15, 123)
        self.assertEqual(caught, [])
        self.assertEqual(result["provenance"]["float_roundtrip_loss_count"], 0)
        self.assertEqual(result["payload"]["data"][2:4], [Decimal("1e-400"), Decimal("-1e-400")])

    def test_no_float_warning_for_roundtrippable_values(self):
        client = self.client()
        client._opener.open.return_value = io.BytesIO(b'{"status":"OK","data":[0.1,1.25,1e-300,-0.0,9007199254740993]}')
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", bps.BPSPrecisionWarning)
            result = client.data_with_metadata(15, 123)
        self.assertEqual(caught, [])
        self.assertEqual(result["provenance"]["float_roundtrip_loss_count"], 0)

    def test_request_budget_checks_before_retry_and_after_read(self):
        client = self.client(request_budget=1, timeout=20, retries=2)
        client._opener.open.side_effect = TimeoutError("fictional-secret")
        with patch("indodatakit.bps.time.monotonic", side_effect=[0, 0.1, 0.6, 1.0]), patch("indodatakit.bps.time.sleep") as sleep:
            with self.assertRaisesRegex(bps.BPSError, "budget exhausted"):
                client.variables()
        sleep.assert_not_called()
        self.assertEqual(client._opener.open.call_count, 1)
        self.assertAlmostEqual(client._opener.open.call_args.kwargs["timeout"], 0.9)
        client = self.client(request_budget=1)
        client._opener.open.return_value = response(data=[])
        with patch("indodatakit.bps.time.monotonic", side_effect=[0, 0.1, 0.2, 1.1]):
            with self.assertRaisesRegex(bps.BPSError, "budget exhausted"):
                client.variables()

    def test_request_budget_validated_and_successful_bounded_read(self):
        for invalid in (True, 0, -1, float("nan"), float("inf"), 601, "2"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.client(request_budget=invalid)
        client = self.client(request_budget=2)
        client._opener.open.return_value = response(data=[1])
        self.assertEqual(client.variables()["data"], [1])
        client._opener.open.return_value = response(data=[1])
        with patch("indodatakit.bps._MAX_BYTES", 5), self.assertRaisesRegex(bps.BPSError, "32 MiB"):
            client.variables()

    def test_bad_mode(self):
        for mode in (None, "Decimal", True, 1, []):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                bps.BPSClient("synthetic", number_mode=mode)

    def test_exact_rejects_bad_json_and_nonfinite(self):
        for raw in (
            b'{"status":"OK","data":NaN}',
            b'{"status":"OK","data":Infinity}',
            b'{"status":"OK","data":-Infinity}',
            b'{"status":"OK","data":1e99999999999999999999999}',
            b'{"status":"OK","data":{"value":1.2,"value":2.3}}',
        ):
            with self.subTest(raw=raw):
                client = self.client(number_mode="decimal", retries=2)
                client._opener.open.return_value = io.BytesIO(raw)
                with self.assertRaises(bps.BPSError) as error:
                    client.variables()
                self.assertFalse(error.exception.retryable)
                self.assertEqual(client._opener.open.call_count, 1)
                self.assertNotIn("fictional-secret", str(error.exception))

    def test_provenance_original_response_and_safe_request_locator(self):
        body = (b'{"status":"OK", "var":[{"val":15,"unit":"kg"}], '
                b'"datacontent":{"11501230":9007199254740993.0}}\n')
        client = self.client(number_mode="decimal", lang="eng")
        client._opener.open.return_value = io.BytesIO(body)
        before = datetime.now(timezone.utc)
        result = client.data_with_metadata("0015", "123", domain="0000")
        after = datetime.now(timezone.utc)
        metadata = result["provenance"]
        self.assertEqual(result["payload"]["var"][0]["unit"], "kg")
        self.assertEqual(result["payload"]["datacontent"]["11501230"], Decimal("9007199254740993.0"))
        self.assertEqual(metadata["response_sha256"], sha256(body).hexdigest())
        self.assertEqual(metadata["provider"], "Badan Pusat Statistik (BPS)")
        self.assertEqual(metadata["attribution"], bps.ATTRIBUTION)
        self.assertEqual(metadata["terms_url"], bps.TERMS_URL)
        self.assertEqual(metadata["documentation_url"], bps.DOCUMENTATION_URL)
        self.assertEqual(metadata["api_version"], "v1")
        self.assertEqual(metadata["indodatakit_version"], __version__)
        self.assertEqual((metadata["domain"], metadata["variable"], metadata["period"]),
                         ("0000", "0015", "123"))
        self.assertEqual(metadata["language"], "eng")
        self.assertEqual(metadata["number_mode"], "decimal")
        self.assertEqual(metadata["endpoint"], "https://webapi.bps.go.id/v1/api/list/model/data/domain/0000/var/0015/th/123")
        received = datetime.fromisoformat(metadata["retrieved_at"])
        self.assertEqual(received.utcoffset(), timedelta(0))
        self.assertLessEqual(before, received)
        self.assertLessEqual(received, after)
        self.assertNotIn("fictional-secret-bps", json.dumps(metadata))
        self.assertNotIn("/key/", metadata["endpoint"])
        self.assertEqual(client._opener.open.call_count, 1)
        client._opener.open.return_value = io.BytesIO(body)
        self.assertEqual(client.data("0015", "123"), result["payload"])

    def test_provenance_failure_does_not_expose_credential(self):
        client = self.client()
        secret = "fictional-secret-bps"
        client._opener.open.side_effect = HTTPError(
            "https://example.invalid/key/" + secret, 403, secret, {}, io.BytesIO()
        )
        with self.assertRaises(bps.BPSError) as error:
            client.data_with_metadata(15, 123)
        self.assertNotIn(secret, str(error.exception))
        self.assertEqual(error.exception.status_code, 403)


class CatalogPagination(unittest.TestCase):
    def setUp(self):
        self.client = bps.BPSClient("synthetic-token")
        self.client._opener = Mock()
        self.open = self.client._opener.open

    def test_domains_two_pages_preserve_ids_and_kind(self):
        self.open.side_effect = [
            page(1, 2, [{"domain_id": "0000", "domain_name": "National"}], count=1, total=2),
            page("2", "2", [{"domain_id": "1100", "domain_name": "Example"}], count="1", total="2"),
        ]
        self.assertEqual([r["domain_id"] for r in self.client.iter_domains("all")], ["0000", "1100"])
        urls = [call.args[0].full_url for call in self.open.call_args_list]
        self.assertTrue(urls[0].endswith("/domain/type/all/key/synthetic-token?lang=ind&page=1"))
        self.assertTrue(urls[1].endswith("/domain/type/all/key/synthetic-token?lang=ind&page=2"))

    def test_periods_two_pages_and_correct_parameters(self):
        self.open.side_effect = [page(1, 2, [{"th_id": 100}], total=2, count=1),
                                 page(2, 2, [{"th_id": "123"}], total=2, count=1)]
        self.assertEqual(list(self.client.iter_periods(145, domain="3200")),
                         [{"th_id": 100}, {"th_id": "123"}])
        urls = [call.args[0].full_url for call in self.open.call_args_list]
        self.assertTrue(urls[0].endswith("/list/model/th/domain/3200/key/synthetic-token?lang=ind&var=145&page=1"))
        self.assertTrue(urls[1].endswith("&var=145&page=2"))

    def test_domains_require_four_digit_string_no_guessing(self):
        for value in (0, 1100, "0", "a100", "12345", True, None):
            self.open.return_value = page(1, 1, [{"domain_id": value}])
            with self.subTest(value=value), self.assertRaises(bps.BPSError):
                list(self.client.iter_domains())

    def test_duplicates_and_inconsistent_totals_all_catalogs(self):
        for iterator, key, first, repeated in (
            (lambda: self.client.iter_domains(), "domain_id", "1100", "1100"),
            (lambda: self.client.iter_variables(), "var_id", 145, "0145"),
            (lambda: self.client.iter_periods(145), "th_id", 100, "0100"),
        ):
            with self.subTest(key=key):
                self.open.side_effect = [page(1, 2, [{key: first}], total=2),
                                         page(2, 2, [{key: repeated}], total=2)]
                with self.assertRaisesRegex(bps.BPSError, "Duplicate"):
                    list(iterator())
                self.open.side_effect = [page(1, 2, [{key: first}], total=3), response(data=[])]
                with self.assertRaises(bps.BPSError):
                    list(iterator())

    def test_max_pages_detected_before_returning_incomplete_catalog(self):
        self.open.return_value = page(1, 2, [{"th_id": 100}], total=2)
        iterator = self.client.iter_periods(145, max_pages=1)
        with self.assertRaisesRegex(bps.BPSError, "page limit"):
            next(iterator)
        self.open.assert_called_once()

    def test_max_items_advertised_detected_before_yield(self):
        self.open.return_value = page(1, 2, [{"domain_id": "1100"}], total=2)
        iterator = self.client.iter_domains(max_items=1)
        with self.assertRaisesRegex(bps.BPSError, "item limit"):
            next(iterator)
        self.open.assert_called_once()

    def test_max_items_detects_observed_total_when_metadata_missing(self):
        self.open.side_effect = [page(1, 2, [{"th_id": 100}]), page(2, 2, [{"th_id": 123}])]
        iterator = self.client.iter_periods(145, max_items=1)
        self.assertEqual(next(iterator), {"th_id": 100})
        with self.assertRaisesRegex(bps.BPSError, "item limit"):
            next(iterator)

    def test_empty_catalog_page_zero_or_one(self):
        for pages in (0, 1):
            self.open.return_value = page(1, pages, [], count=0, total=0, per_page=0)
            self.assertEqual(list(self.client.iter_domains()), [])
        self.open.return_value = response(**{"data-availability": "list-not-available"})
        self.assertEqual(list(self.client.iter_periods(145)), [])

    def test_contradictory_empty_and_page_size_fails(self):
        for payload in (
            page(1, 1, [], total=1),
            page(1, 1, [{"domain_id": "1100"}], per_page=0),
            page(1, 1, [{"domain_id": "1100"}], per_page=True),
            page(1, 0, [{"domain_id": "1100"}]),
            response(data={"page": 1, "pages": 1}),
            response(data=[{"page": 1, "pages": 1}, [], []]),
        ):
            with self.subTest(payload=payload), self.assertRaises(bps.BPSError):
                self.open.return_value = payload
                list(self.client.iter_domains())

    def test_invalid_limits_or_identifiers_never_request(self):
        for iterator in (
            self.client.iter_domains("wrong"),
            self.client.iter_domains([]),
            self.client.iter_domains(max_pages=0),
            self.client.iter_domains(max_items=0),
            self.client.iter_variables("abc"),
            self.client.iter_variables(max_items=True),
            self.client.iter_periods("bad"),
            self.client.iter_periods(145, domain="12"),
            self.client.iter_periods(145, max_pages=True),
            self.client.iter_periods(145, max_items=5.2),
        ):
            with self.subTest(iterator=iterator), self.assertRaises(ValueError):
                list(iterator)
        self.open.assert_not_called()


class TypedObservationValidation(unittest.TestCase):
    def test_literals_preserved_and_classified_without_guessing(self):
        values = [0, Decimal("9007199254740993.0"), 1.5, None, "-", "", "1,23", "NA"]
        raw = table(values)
        result = bps.observations(raw, typed=True)
        self.assertEqual([r["value"] for r in result], values)
        self.assertEqual([r["value_kind"] for r in result],
                         ["number", "number", "number", "null", "text", "text", "text", "text"])
        self.assertIs(type(result[1]["value"]), Decimal)
        self.assertEqual(result[0]["vervar_id"], "1")
        self.assertEqual(result[0]["var"], "Example")
        self.assertNotIn("value_kind", bps.observations(raw)[0])

    def test_bad_typed_values_reject_not_silent_coercion(self):
        for value in (False, [], {"value": 1}, float("nan"), float("inf"),
                      Decimal("NaN"), Decimal("Infinity"), Decimal("sNaN")):
            with self.subTest(value=str(value)), self.assertRaises(bps.BPSError):
                bps.observations(table([value]), typed=True)
        self.assertEqual(bps.observations(table([{"old": "raw"}]))[0]["value"], {"old": "raw"})

    def test_bad_typed_labels_reject_and_null_label_is_valid(self):
        body = table([1])
        body["tahun"][0]["label"] = {"secret": "not a label"}
        with self.assertRaisesRegex(bps.BPSError, "Invalid label") as error:
            bps.observations(body, typed=True)
        self.assertNotIn("secret", str(error.exception))
        self.assertEqual(bps.observations(body)[0]["tahun"], {"secret": "not a label"})
        body["tahun"][0].pop("label")
        self.assertIsNone(bps.observations(body, typed=True)[0]["tahun"])

    def test_iterator_partial_then_failure_list_fails_atomically(self):
        body = table([1, ["bad"]])
        iterator = bps.iter_observations(body, typed=True)
        self.assertEqual(next(iterator)["value"], 1)
        with self.assertRaises(bps.BPSError):
            next(iterator)
        with self.assertRaises(bps.BPSError):
            bps.observations(body, typed=True)

    def test_empty_table_and_invalid_flag(self):
        self.assertEqual(bps.observations({"datacontent": {}}, typed=True), [])
        for flag in (None, 1, "true"):
            with self.assertRaises(ValueError):
                bps.observations({"datacontent": {}}, typed=flag)


if __name__ == "__main__":
    unittest.main()
