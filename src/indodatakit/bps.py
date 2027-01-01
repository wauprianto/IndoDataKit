"""Small read-only BPS Web API client plus an offline dynamic-table decoder."""

from __future__ import annotations

import json
import math
import os
import re
import time
import warnings
from collections.abc import Callable, Iterator
from datetime import datetime, timezone
from decimal import Decimal, DecimalException
from email.utils import parsedate_to_datetime
from hashlib import sha256
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

_BASE = "https://webapi.bps.go.id/v1/api/"
_MAX_BYTES = 32 * 1024 * 1024
ATTRIBUTION = "Layanan ini menggunakan API Badan Pusat Statistik (BPS)."
TERMS_URL = "https://webapi.bps.go.id/developer/"
DOCUMENTATION_URL = "https://webapi.bps.go.id/documentation/"
_TRANSIENT_HTTP = frozenset((408, 429, 500, 502, 503, 504))
_DIMENSIONS = ("vervar", "var", "turvar", "tahun", "turtahun")


class BPSPrecisionWarning(RuntimeWarning):
    """At least one fractional JSON token lost decimal round-trip precision."""

    def __init__(self, message: str):
        super().__init__(message)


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


def _finite_decimal(value: str) -> Decimal:
    """Parse a JSON fractional/exponent token exactly, never via float."""
    try:
        result = Decimal(value)
    except DecimalException:
        raise ValueError("Invalid decimal JSON number") from None
    if not result.is_finite():
        raise ValueError("Nonfinite JSON number")
    return result


def _pagination_integer(value: Any) -> int:
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,16}", value):
        return int(value)
    raise ValueError("Invalid pagination integer")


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
    """BPS Web API v1. Read BPS_API_KEY unless a key is explicitly supplied.

    The default number_mode="float" retains the legacy JSON types.
    number_mode="decimal" decodes JSON fractional and exponent numbers
    as exact Decimal objects. Integers and text values remain unchanged.
    In float mode, decimal round-trip loss emits BPSPrecisionWarning.
    Optional request_budget is a soft per-request limit across attempts,
    chunk reads and retry waits; it is not a hard cancellation deadline.
    """

    def __init__(self, api_key: str | None = None, *, lang: str = "ind",
                 timeout: float = 20, retries: int = 0, max_retry_wait: float = 10,
                 number_mode: str = "float", request_budget: float | None = None):
        key = os.environ.get("BPS_API_KEY") if api_key is None else api_key
        if not isinstance(key, str) or not key.strip() or key.strip() in {".", ".."}:
            raise ValueError("Set BPS_API_KEY or pass api_key")
        if not isinstance(lang, str) or lang not in {"ind", "eng"}:
            raise ValueError("Use ind or eng for BPS")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 120:
            raise ValueError("Use a timeout between 0 and 120 seconds")
        if type(retries) is not int or not 0 <= retries <= 3:
            raise ValueError("retries must be an integer from 0 to 3")
        if (isinstance(max_retry_wait, bool) or not isinstance(max_retry_wait, (int, float))
                or not 0 <= max_retry_wait <= 60):
            raise ValueError("max_retry_wait must be finite and between 0 and 60 seconds")
        if not isinstance(number_mode, str) or number_mode not in {"float", "decimal"}:
            raise ValueError("number_mode must be float or decimal")
        if (request_budget is not None and
                (type(request_budget) not in (int, float) or not 0 < request_budget <= 600)):
            raise ValueError("Use a request_budget between 0 and 600 seconds")
        self._request_budget = request_budget
        self._number_mode = number_mode
        self._key = key.strip()
        self._lang = lang
        self._timeout = timeout
        self._retries = retries
        self._max_retry_wait = max_retry_wait
        self._opener = build_opener(_NoRedirect())

    def _get(self, path: str, **params: str | int) -> dict[str, Any]:
        body, _, _, _ = self._request(path, **params)
        return body

    def _request(self, path: str, **params: str | int) -> tuple[dict[str, Any], str, str, int]:
        query = urlencode({"lang": self._lang, **params})
        url = _BASE + path + "/key/" + quote(self._key, safe="") + "?" + query
        req = Request(url, headers={"Accept": "application/json", "User-Agent": "IndoDataKit"})
        remaining_wait = self._max_retry_wait
        deadline = None if self._request_budget is None else time.monotonic() + self._request_budget

        def remaining() -> float:
            if deadline is None:
                return self._timeout
            left = deadline - time.monotonic()
            if left <= 0:
                raise BPSError("BPS request time budget exhausted")
            return left

        # A count, not the data, is disclosed. Compare decimal round-trip
        # rather than exact binary representation: ordinary 0.1 should not warn.
        precision_losses = 0

        def parse_float(token: str) -> float:
            nonlocal precision_losses
            result = _finite_float(token)
            if Decimal(str(result)) != _finite_decimal(token):
                precision_losses += 1
            return result
        for attempt in range(self._retries + 1):
            retry_after = None
            try:
                with self._opener.open(req, timeout=min(self._timeout, remaining())) as response:
                    if deadline is None:
                        raw = response.read(_MAX_BYTES + 1)
                    else:
                        # read1 checks between chunks instead of waiting for
                        # a full large read. DNS, handshake and an individual
                        # socket read can still block: this is a soft budget,
                        # not a hard wall-clock cancellation guarantee.
                        chunks = bytearray()
                        while len(chunks) <= _MAX_BYTES:
                            remaining()
                            chunk = response.read1(min(64 * 1024, _MAX_BYTES + 1 - len(chunks)))
                            if not chunk:
                                break
                            chunks.extend(chunk)
                        raw = bytes(chunks)
                    remaining()
                if len(raw) > _MAX_BYTES:
                    raise BPSError("BPS response exceeds 32 MiB. Narrow the request.")
                received_at = datetime.now(timezone.utc).isoformat()
                parse_number = _finite_decimal if self._number_mode == "decimal" else parse_float
                body = json.loads(raw, object_pairs_hook=_unique_json,
                                  parse_constant=_invalid_constant, parse_float=parse_number)
                remaining()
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
            if deadline is not None and delay >= remaining():
                raise BPSError("BPS request time budget exhausted") from None
            time.sleep(delay)
            remaining_wait -= delay
        if not isinstance(body, dict) or str(body.get("status", "")).upper() not in {"OK", "200"}:
            raise BPSError("BPS rejected the request or returned an unexpected response")
        if precision_losses:
            warnings.warn(
                "BPS float mode lost decimal round-trip precision; use number_mode='decimal' for exact values",
                BPSPrecisionWarning, stacklevel=2,
            )
        return body, sha256(raw).hexdigest(), received_at, precision_losses

    def domains(self, kind: str = "prov", *, page: int = 1) -> dict[str, Any]:
        if (not isinstance(kind, str) or kind not in {"all", "prov", "kab"}
                or type(page) is not int or page < 1):
            raise ValueError("Choose prov, kab or all and a positive page number")
        return self._get(f"domain/type/{kind}", page=page)

    def variables(self, domain: str = "0000", *, page: int = 1) -> dict[str, Any]:
        if type(page) is not int or page < 1:
            raise ValueError("Page must be a positive integer")
        return self._get(f"list/model/var/domain/{_domain(domain)}", page=page)

    def iter_domains(self, kind: str = "prov", *, max_pages: int = 100,
                     max_items: int = 100_000) -> Iterator[dict[str, Any]]:
        """Read a bounded complete domain catalog without guessing missing IDs.

        Domain IDs are four-digit service-domain strings, not statistical
        region codes. Consume the iterator fully before treating it as complete.
        """
        if not isinstance(kind, str) or kind not in {"all", "prov", "kab"}:
            raise ValueError("Choose prov, kab or all")
        yield from self._iter_catalog(
            lambda page: self.domains(kind, page=page), id_field="domain_id",
            identifier=_domain, name="domain", max_pages=max_pages, max_items=max_items,
        )

    def iter_variables(self, domain: str = "0000", *, max_pages: int = 100,
                       max_items: int = 100_000) -> Iterator[dict[str, Any]]:
        """Read pages in order and fail explicitly on an incomplete catalog.

        Pages already yielded are not rolled back if a later page fails;
        consume the iterator completely before treating the catalog as complete.
        """
        _domain(domain)
        yield from self._iter_catalog(
            lambda page: self.variables(domain, page=page), id_field="var_id",
            identifier=_pagination_integer, name="variable", max_pages=max_pages,
            max_items=max_items,
        )

    def _iter_catalog(self, fetch: Callable[[int], dict[str, Any]], *,
                      id_field: str, identifier: Callable[[Any], int | str], name: str,
                      max_pages: int, max_items: int) -> Iterator[dict[str, Any]]:
        if type(max_pages) is not int or max_pages < 1:
            raise ValueError("max_pages must be a positive integer")
        if type(max_items) is not int or max_items < 1:
            raise ValueError("max_items must be a positive integer")
        expected_pages: int | None = None
        expected_total: int | None = None
        seen: set[int | str] = set()

        for page in range(1, max_pages + 1):
            body = fetch(page)
            data = body.get("data")
            absent = body.get("data-availability") == "list-not-available"
            if absent or data == []:
                if page == 1 and (data == [] or (absent and data is None)):
                    return
                raise BPSError("BPS catalog ended before the declared final page")
            try:
                if not isinstance(data, list) or len(data) != 2:
                    raise ValueError
                info, items = data
                if not isinstance(info, dict) or not isinstance(items, list):
                    raise TypeError
                pages = _pagination_integer(info["pages"])
                current = _pagination_integer(info["page"])
                if current != page:
                    raise ValueError
                if expected_pages is not None and pages != expected_pages:
                    raise ValueError
                expected_pages = pages
                if "total" in info:
                    total = _pagination_integer(info["total"])
                    if expected_total is not None and expected_total != total:
                        raise ValueError
                    expected_total = total
                if "count" in info and _pagination_integer(info["count"]) != len(items):
                    raise ValueError
                if "per_page" in info:
                    per_page = _pagination_integer(info["per_page"])
                    if len(items) > per_page:
                        raise ValueError
                if not items:
                    if page == 1 and pages in (0, 1) and expected_total in (None, 0):
                        return
                    raise ValueError
                if pages < page:
                    raise ValueError
                page_ids: set[int | str] = set()
                for item in items:
                    if not isinstance(item, dict):
                        raise TypeError
                    item_id = identifier(item[id_field])
                    if item_id in seen or item_id in page_ids:
                        raise BPSError(f"Duplicate BPS {name} identifier in catalog")
                    page_ids.add(item_id)
                size = len(seen) + len(page_ids)
                if expected_total is not None and (
                    size > expected_total or (page == pages and size != expected_total)
                ):
                    raise ValueError
            except (TypeError, ValueError, AttributeError, KeyError, OverflowError):
                raise BPSError("Unexpected or inconsistent BPS pagination metadata") from None
            if pages > max_pages:
                raise BPSError("BPS page limit exceeded. Raise max_pages to read the full catalog.")
            if size > max_items or (expected_total is not None and expected_total > max_items):
                raise BPSError("BPS item limit exceeded. Raise max_items to read the full catalog.")
            seen.update(page_ids)
            yield from items
            if page == pages:
                return
        raise BPSError("BPS page limit exceeded. Raise max_pages to read the full catalog.")

    def data(self, variable: int | str, period: int | str, *, domain: str = "0000") -> dict[str, Any]:
        """Use BPS period IDs, not calendar years. Return the response with metadata."""
        return self._get(f"list/model/data/domain/{_domain(domain)}/var/{_digits(variable)}/th/{_digits(period)}")

    def data_with_metadata(self, variable: int | str, period: int | str, *,
                           domain: str = "0000") -> dict[str, Any]:
        """Fetch a table with credential-free retrieval provenance.

        Keep the original response, including its dimensions, units and
        definitions as supplied by BPS. The digest covers the received
        response bytes, not a reserialized JSON representation. Metadata
        describes retrieval, not a guarantee that the data is current.
        """
        from . import __version__

        domain_id, variable_id, period_id = _domain(domain), _digits(variable), _digits(period)
        path = f"list/model/data/domain/{domain_id}/var/{variable_id}/th/{period_id}"
        payload, digest, received_at, precision_losses = self._request(path)
        return {
            "payload": payload,
            "provenance": {
                "provider": "Badan Pusat Statistik (BPS)",
                "api_version": "v1",
                "indodatakit_version": __version__,
                "attribution": ATTRIBUTION,
                "terms_url": TERMS_URL,
                "documentation_url": DOCUMENTATION_URL,
                "endpoint": _BASE + path,
                "domain": domain_id,
                "variable": variable_id,
                "period": period_id,
                "language": self._lang,
                "number_mode": self._number_mode,
                "float_roundtrip_loss_count": precision_losses,
                "retrieved_at": received_at,
                "response_sha256": digest,
            },
        }

    def periods(self, variable: int | str, *, domain: str = "0000",
                page: int = 1) -> dict[str, Any]:
        """List one page of available BPS period IDs for a variable."""
        if type(page) is not int or page < 1:
            raise ValueError("Page must be a positive integer")
        return self._get(f"list/model/th/domain/{_domain(domain)}", var=_digits(variable), page=page)

    def iter_periods(self, variable: int | str, *, domain: str = "0000",
                     max_pages: int = 100, max_items: int = 100_000) -> Iterator[dict[str, Any]]:
        """Read a bounded complete catalog of period IDs for a variable."""
        var_id, domain_id = _digits(variable), _domain(domain)
        yield from self._iter_catalog(
            lambda page: self.periods(var_id, domain=domain_id, page=page), id_field="th_id",
            identifier=_pagination_integer, name="period", max_pages=max_pages,
            max_items=max_items,
        )


def _value_kind(value: Any) -> str:
    """Validate scalar observations without assuming BPS text conventions."""
    if value is None:
        return "null"
    if isinstance(value, str):
        return "text"
    if type(value) is int:
        return "number"
    if type(value) is float and math.isfinite(value):
        return "number"
    if isinstance(value, Decimal) and value.is_finite():
        return "number"
    raise BPSError("Expected a finite number, text or null BPS observation value")


def iter_observations(payload: dict[str, Any], *, typed: bool = False) -> Iterator[dict[str, Any]]:
    """Decode five-part BPS datacontent keys using the supplied dimensions.

    Match only existing keys. A collision raises BPSError. Earlier rows may
    have been yielded before a later malformed key; fully consume before
    treating the table as complete.

    typed=True validates that labels are text or null and observation values
    are finite numbers, text or null. Each row then includes value_kind.
    Text is preserved literally: a dash, numeric-looking string or blank is
    not silently converted to a number or interpreted as a missing-data code.
    """
    if type(typed) is not bool:
        raise ValueError("typed must be a boolean")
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
            label = item.get("label")
            if typed and label is not None and not isinstance(label, str):
                raise BPSError(f"Invalid label in BPS dimension {field}")
            lookup[code] = label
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
        if typed:
            row["value_kind"] = _value_kind(value)
        for field, code, (lookup, _) in zip(_DIMENSIONS, valid[0], indices):
            row[field + "_id"] = code
            row[field] = lookup[code]
        yield row


def observations(payload: dict[str, Any], *, typed: bool = False) -> list[dict[str, Any]]:
    """Decode the complete table atomically into a list (legacy by default)."""
    return list(iter_observations(payload, typed=typed))
