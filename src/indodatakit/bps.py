"""Small read-only BPS Web API client plus an offline dynamic-table decoder."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
import json
import math
import os
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

_BASE = "https://webapi.bps.go.id/v1/api/"
_MAX_BYTES = 32 * 1024 * 1024
ATTRIBUTION = "Layanan ini menggunakan API Badan Pusat Statistik (BPS)."
TERMS_URL = "https://webapi.bps.go.id/developer/"
_TRANSIENT_HTTP = frozenset((408, 429, 500, 502, 503, 504))
_DIMENSIONS = ("vervar", "var", "turvar", "tahun", "turtahun")


class BPSError(RuntimeError):
    """Network, API or data shape error. No request URL is included."""

    def __init__(self, message: str, *, status_code: int | None = None,
                 retryable: bool = False):
        self.status_code = status_code
        self.retryable = retryable
        super().__init__(message)


def _retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        if re.fullmatch(r"[0-9]+", value.strip()):
            return float(value) if len(value.strip()) <= 16 else math.inf
        when = parsedate_to_datetime(value)
        if when.tzinfo is None:
            return None
        return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


def _unique_json(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON fields")
    return result


def _invalid_constant(value: str) -> Any:
    raise ValueError("Nonfinite JSON constant")


def _finite_float(value: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Nonfinite JSON number")
    return result


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # The service puts the credential in the URL path.
        return None


def _digits(value: str | int) -> str:
    if not re.fullmatch(r"[0-9]{1,16}", str(value)):
        raise ValueError("Expected a numeric BPS identifier")
    return str(value)


def _domain(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}", value):
        raise ValueError("Use a four-digit domain string such as 0000")
    return value


class BPSClient:
    """BPS Web API v1. Read BPS_API_KEY unless a key is explicitly supplied."""

    def __init__(self, api_key: str | None = None, *, lang: str = "ind",
                 timeout: float = 20, retries: int = 0, max_retry_wait: float = 10):
        key = os.environ.get("BPS_API_KEY") if api_key is None else api_key
        if not isinstance(key, str) or not key.strip() or key.strip() in {".", ".."}:
            raise ValueError("Set BPS_API_KEY or pass api_key")
        if lang not in {"ind", "eng"}:
            raise ValueError("Use ind or eng for BPS")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 120:
            raise ValueError("Use a timeout between 0 and 120 seconds")
        if type(retries) is not int or not 0 <= retries <= 3:
            raise ValueError("retries must be an integer from 0 to 3")
        if (isinstance(max_retry_wait, bool) or not isinstance(max_retry_wait, (int, float))
                or not 0 <= max_retry_wait <= 60):
            raise ValueError("max_retry_wait must be finite and between 0 and 60 seconds")
        self._key = key.strip()
        self._lang = lang
        self._timeout = timeout
        self._retries = retries
        self._max_retry_wait = max_retry_wait
        self._opener = build_opener(_NoRedirect())

    def _get(self, path: str, **params: str | int) -> dict[str, Any]:
        query = urlencode({"lang": self._lang, **params})
        url = _BASE + path + "/key/" + quote(self._key, safe="") + "?" + query
        req = Request(url, headers={"Accept": "application/json", "User-Agent": "IndoDataKit"})
        remaining_wait = self._max_retry_wait
        for attempt in range(self._retries + 1):
            retry_after = None
            try:
                with self._opener.open(req, timeout=self._timeout) as response:
                    raw = response.read(_MAX_BYTES + 1)
                if len(raw) > _MAX_BYTES:
                    raise BPSError("BPS response exceeds 32 MiB. Narrow the request.")
                body = json.loads(raw, object_pairs_hook=_unique_json,
                                  parse_constant=_invalid_constant, parse_float=_finite_float)
                break
            except HTTPError as exc:
                code = exc.code
                retry_after = _retry_after(exc.headers.get("Retry-After") if exc.headers else None)
                exc.close()
                error = BPSError(f"BPS HTTP {code}", status_code=code,
                                 retryable=code in _TRANSIENT_HTTP)
            except (OSError, HTTPException, ValueError, RecursionError) as exc:
                # Retry only transport failures that are plausibly transient.
                # TLS/certificate failures and malformed payloads are permanent.
                cause = exc.reason if isinstance(exc, URLError) else exc
                error = BPSError("Could not retrieve or decode the BPS response",
                                 retryable=isinstance(cause, (TimeoutError, ConnectionError)))
            if not error.retryable or attempt == self._retries:
                raise error from None
            delay = max(0.5 * (2 ** attempt), retry_after or 0.0)
            if delay > remaining_wait:
                # Never shorten Retry-After to fit the budget.
                raise error from None
            time.sleep(delay)
            remaining_wait -= delay
        if not isinstance(body, dict) or str(body.get("status", "")).upper() not in {"OK", "200"}:
            raise BPSError("BPS rejected the request or returned an unexpected response")
        return body

    def domains(self, kind: str = "prov", *, page: int = 1) -> dict[str, Any]:
        if kind not in {"all", "prov", "kab"} or type(page) is not int or page < 1:
            raise ValueError("Choose prov, kab or all and a positive page number")
        return self._get(f"domain/type/{kind}", page=page)

    def variables(self, domain: str = "0000", *, page: int = 1) -> dict[str, Any]:
        if type(page) is not int or page < 1:
            raise ValueError("Page must be a positive integer")
        return self._get(f"list/model/var/domain/{_domain(domain)}", page=page)

    def iter_variables(self, domain: str = "0000", *, max_pages: int = 100) -> Iterator[dict]:
        """Read pages in order and fail explicitly on an incomplete catalog.

        Pages already yielded are not rolled back if a later page fails;
        consume the iterator completely before treating the catalog as complete.
        """
        if type(max_pages) is not int or max_pages < 1:
            raise ValueError("max_pages must be a positive integer")
        _domain(domain)
        expected_pages: int | None = None
        expected_total: int | None = None
        seen: set[int] = set()

        def nonnegative(value: Any) -> int:
            if type(value) is int and value >= 0:
                return value
            if isinstance(value, str) and re.fullmatch(r"[0-9]{1,16}", value):
                return int(value)
            raise ValueError("Invalid pagination integer")

        for page in range(1, max_pages + 1):
            body = self.variables(domain, page=page)
            data = body.get("data")
            absent = body.get("data-availability") == "list-not-available"
            if absent or data == []:
                if page == 1 and (data == [] or (absent and data is None)):
                    return
                raise BPSError("BPS catalog ended before the declared final page")
            try:
                info, items = data
                if not isinstance(info, dict) or not isinstance(items, list):
                    raise ValueError
                pages = nonnegative(info["pages"])
                current = nonnegative(info["page"])
                if current != page or pages < page:
                    raise ValueError
                if expected_pages is not None and pages != expected_pages:
                    raise ValueError
                expected_pages = pages
                if "total" in info:
                    total = nonnegative(info["total"])
                    if expected_total is not None and expected_total != total:
                        raise ValueError
                    expected_total = total
                if "count" in info and nonnegative(info["count"]) != len(items):
                    raise ValueError
                if not items:
                    if page == 1 and pages == 1 and expected_total in (None, 0):
                        return
                    raise ValueError
                page_ids: set[int] = set()
                for item in items:
                    if not isinstance(item, dict):
                        raise ValueError
                    identifier = nonnegative(item["var_id"])
                    if identifier in seen or identifier in page_ids:
                        raise BPSError("Duplicate BPS variable identifier in catalog")
                    page_ids.add(identifier)
                size = len(seen) + len(page_ids)
                if expected_total is not None and (
                    size > expected_total or (page == pages and size != expected_total)
                ):
                    raise ValueError
            except (TypeError, ValueError, AttributeError, KeyError, OverflowError):
                raise BPSError("Unexpected or inconsistent BPS pagination metadata") from None
            if pages > max_pages:
                raise BPSError("BPS page limit exceeded. Raise max_pages to read the full catalog.")
            seen.update(page_ids)
            yield from items
            if page == pages:
                return
        raise BPSError("BPS page limit exceeded. Raise max_pages to read the full catalog.")

    def data(self, variable: int | str, period: int | str, *, domain: str = "0000") -> dict[str, Any]:
        """Use BPS period IDs, not calendar years. Return the response with metadata."""
        return self._get(f"list/model/data/domain/{_domain(domain)}/var/{_digits(variable)}/th/{_digits(period)}")

    def periods(self, variable: int | str, *, domain: str = "0000",
                page: int = 1) -> dict[str, Any]:
        """List one page of available BPS period IDs for a variable."""
        if type(page) is not int or page < 1:
            raise ValueError("Page must be a positive integer")
        return self._get(f"list/model/th/domain/{_domain(domain)}", var=_digits(variable), page=page)


def iter_observations(payload: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Decode five-part BPS datacontent keys using the supplied dimensions.

    Match only existing keys. A collision raises BPSError. Earlier rows may
    have been yielded before a later malformed key; fully consume before
    treating the table as complete.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("datacontent"), dict):
        raise BPSError("Expected a dynamic table with a datacontent object")
    if not payload["datacontent"]:
        return
    indices = []
    for field in _DIMENSIONS:
        items = payload.get(field, payload.get("data") if field == "var" else None)
        if not isinstance(items, list) or not items:
            raise BPSError(f"Missing BPS dimension {field}")
        lookup = {}
        for item in items:
            if not isinstance(item, dict) or "val" not in item:
                raise BPSError(f"Invalid BPS dimension {field}")
            code = str(item["val"])
            if not re.fullmatch("[0-9]{1,16}", code) or code in lookup:
                raise BPSError(f"Invalid or duplicate ID in {field}")
            lookup[code] = item.get("label")
        indices.append((lookup, sorted({len(code) for code in lookup})))

    for key, value in payload["datacontent"].items():
        if not isinstance(key, str) or not re.fullmatch("[0-9]{5,80}", key):
            raise BPSError("Invalid BPS observation key")
        # At a given offset, keep at most two paths to detect ambiguity.
        paths: dict[int, list[tuple[str, ...]]] = {0: [()]}
        for lookup, lengths in indices:
            following: dict[int, list[tuple[str, ...]]] = {}
            for start, prefixes in paths.items():
                for length in lengths:
                    stop = start + length
                    code = key[start:stop]
                    if stop <= len(key) and code in lookup:
                        bucket = following.setdefault(stop, [])
                        bucket.extend(p + (code,) for p in prefixes[:2 - len(bucket)])
            paths = following
        valid = paths.get(len(key), [])
        if len(valid) != 1:
            raise BPSError("Unknown or ambiguous BPS observation key")
        row = {"key": key, "value": value}
        for field, code, (lookup, _) in zip(_DIMENSIONS, valid[0], indices):
            row[field + "_id"] = code
            row[field] = lookup[code]
        yield row


def observations(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Decode the complete table atomically into a list (legacy interface)."""
    return list(iter_observations(payload))
