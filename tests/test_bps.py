import io
import json
import os
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from indodatakit.bps import BPSClient, BPSError, observations


def response(**body):
    return io.BytesIO(json.dumps({"status": "OK", **body}).encode())


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.client = BPSClient("fictional-test-key", lang="eng", timeout=5)
        self.client._opener = Mock()
        self.open = self.client._opener.open

    def test_urls(self):
        for call, suffix in (
            (lambda: self.client.domains(), "domain/type/prov/key/fictional-test-key?lang=eng&page=1"),
            (lambda: self.client.variables(page=2), "list/model/var/domain/0000/key/fictional-test-key?lang=eng&page=2"),
            (lambda: self.client.periods(145, page=2), "list/model/th/domain/0000/key/fictional-test-key?lang=eng&var=145&page=2"),
            (lambda: self.client.data(145, 100), "list/model/data/domain/0000/var/145/th/100/key/fictional-test-key?lang=eng"),
        ):
            self.open.return_value = response()
            call()
            self.assertEqual(self.open.call_args.args[0].full_url, "https://webapi.bps.go.id/v1/api/" + suffix)
            self.assertEqual(self.open.call_args.kwargs["timeout"], 5)

    def test_env(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                BPSClient()
        with patch.dict(os.environ, {"BPS_API_KEY": "fictional-secret"}):
            self.assertNotIn("fictional-secret", repr(BPSClient()))

    def test_bad_args_no_requests(self):
        for f in (lambda: self.client.domains("invalid"), lambda: self.client.data("1/x", 2),
                  lambda: self.client.variables("123"), lambda: self.client.variables(page=0),
                  lambda: self.client.periods(145, page=0), lambda: self.client.periods(145, page=True),
                  lambda: BPSClient("a", timeout=0), lambda: BPSClient("a", lang="id")):
            with self.assertRaises(ValueError):
                f()
        self.open.assert_not_called()

    def test_safe_network_errors(self):
        secret = "fictional-test-key"
        for error in (HTTPError("https://example.invalid/" + secret, 403, secret, {}, io.BytesIO()),
                      URLError(secret), TimeoutError(secret)):
            self.open.side_effect = error
            with self.assertRaises(BPSError) as ctx:
                self.client.variables()
            self.assertNotIn(secret, str(ctx.exception))

    def test_bad_responses(self):
        for result in (io.BytesIO(b"html"), response(status="Error"), io.BytesIO(b"{}"), io.BytesIO(b"[]")):
            self.open.return_value = result
            with self.assertRaises(BPSError):
                self.client.variables()
        with patch("indodatakit.bps._MAX_BYTES", 5), self.assertRaises(BPSError):
            self.open.return_value = response()
            self.client.variables()

    def test_iter_pages(self):
        self.open.side_effect = [
            response(data=[{"page": p, "pages": "2", "count": 1, "total": "2"},
                           [{"var_id": p}]]) for p in (1, 2)
        ]
        self.assertEqual(list(self.client.iter_variables()), [{"var_id": 1}, {"var_id": 2}])

    def test_pagination_guards(self):
        self.open.return_value = response(data=[{"page": 1, "pages": 2}, [{"var_id": 1}]])
        with self.assertRaisesRegex(BPSError, "page limit"):
            list(self.client.iter_variables(max_pages=1))
        self.assertEqual(self.open.call_count, 1)
        self.open.return_value = response(data=[{"page": 3, "pages": 3}, []])
        with self.assertRaises(BPSError):
            list(self.client.iter_variables())
        self.open.return_value = response(data=[])
        self.assertEqual(list(self.client.iter_variables()), [])


    def test_duplicate_catalog_ids(self):
        self.open.side_effect = [
            response(data=[{"page": 1, "pages": 2}, [{"var_id": 145}]]),
            response(data=[{"page": 2, "pages": 2}, [{"var_id": "0145"}]]),
        ]
        with self.assertRaisesRegex(BPSError, "Duplicate"):
            list(self.client.iter_variables())

    def test_duplicate_ids_within_page(self):
        self.open.return_value = response(
            data=[{"page": 1, "pages": 1}, [{"var_id": 145}, {"var_id": "145"}]]
        )
        with self.assertRaisesRegex(BPSError, "Duplicate"):
            list(self.client.iter_variables())

    def test_early_empty_or_unavailable_catalog_is_error(self):
        for later in (
            response(data=[]),
            response(**{"data-availability": "list-not-available", "data": []}),
            response(data=[{"page": 2, "pages": 3}, []]),
        ):
            self.open.side_effect = [
                response(data=[{"page": 1, "pages": 3}, [{"var_id": 1}]]),
                later,
            ]
            with self.subTest(later=later), self.assertRaises(BPSError):
                list(self.client.iter_variables())

    def test_pagination_metadata_and_count_guards(self):
        for info in (
            {"page": 1, "pages": 2.5},
            {"page": True, "pages": 1},
            {"page": 0, "pages": 1},
            {"pages": 1},
            {"page": 1, "pages": 1, "count": 2},
            {"page": 1, "pages": 1, "total": 0},
            {"page": 1, "pages": 1, "total": 2},
        ):
            self.open.side_effect = None
            self.open.return_value = response(data=[info, [{"var_id": 1}]])
            with self.subTest(info=info), self.assertRaises(BPSError):
                list(self.client.iter_variables())

    def test_reject_changed_page_count_or_total(self):
        for later in (
            {"page": 2, "pages": 3, "total": 3},
            {"page": 2, "pages": 2, "total": 4},
            {"page": 2, "pages": 2, "total": 3},
        ):
            self.open.side_effect = [
                response(data=[{"page": 1, "pages": 2, "total": 2}, [{"var_id": 1}]]),
                response(data=[later, [{"var_id": 2}]]),
            ]
            with self.subTest(later=later), self.assertRaises(BPSError):
                list(self.client.iter_variables())

    def test_invalid_catalog_identifiers(self):
        for item in ({}, {"var_id": True}, {"var_id": -1}, {"var_id": "abc"}, None):
            self.open.side_effect = None
            self.open.return_value = response(data=[{"page": 1, "pages": 1}, [item]])
            with self.subTest(item=item), self.assertRaises(BPSError):
                list(self.client.iter_variables())

    def test_empty_catalog_and_optional_total(self):
        self.open.return_value = response(data=[{"page": 1, "pages": 1, "total": 0}, []])
        self.assertEqual(list(self.client.iter_variables()), [])
        self.open.return_value = response(data=[{"page": 1, "pages": 1}, [{"var_id": "145"}]])
        self.assertEqual(list(self.client.iter_variables()), [{"var_id": "145"}])


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.table = {
            "var": [{"val": 15, "label": "Demo"}], "vervar": [{"val": "01", "label": "A"}],
            "turvar": [{"val": 0}], "tahun": [{"val": 123, "label": "2023"}],
            "turtahun": [{"val": 0}], "datacontent": {"011501230": 0},
        }

    def test_sparse_and_legacy(self):
        result = observations(self.table)
        self.assertEqual(result[0]["value"], 0)
        self.assertEqual(result[0]["vervar_id"], "01")
        self.assertEqual(result[0]["tahun"], "2023")
        self.table["data"] = self.table.pop("var")
        self.assertEqual(observations(self.table), result)
        self.assertEqual(observations({"datacontent": {}}), [])

    def test_invalid(self):
        for body in ({}, {"datacontent": []}, {**self.table, "datacontent": {"22222222": None}},
                     {**self.table, "tahun": [{"val": 2}, {"val": 2}]}):
            with self.assertRaises(BPSError):
                observations(body)

    def test_ambiguous(self):
        self.table["var"] = [{"val": 15}, {"val": 5}]
        self.table["vervar"] = [{"val": "01"}, {"val": "011"}]
        with self.assertRaises(BPSError):
            observations(self.table)
