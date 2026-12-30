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
            (lambda: self.client.periods(145), "list/model/th/domain/0000/key/fictional-test-key?lang=eng&var=145"),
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
        self.open.side_effect = [response(data=[{"page": p, "pages": "2"}, [{"id": p}]]) for p in (1, 2)]
        self.assertEqual(list(self.client.iter_variables()), [{"id": 1}, {"id": 2}])

    def test_pagination_guards(self):
        self.open.return_value = response(data=[{"pages": 2}, []])
        with self.assertRaises(BPSError):
            list(self.client.iter_variables(max_pages=1))
        self.open.return_value = response(data=[{"page": 3, "pages": 3}, []])
        with self.assertRaises(BPSError):
            list(self.client.iter_variables())
        self.open.return_value = response(data=[])
        self.assertEqual(list(self.client.iter_variables()), [])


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
