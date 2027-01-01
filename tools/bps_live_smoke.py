"""Protected, bounded BPS Web API smoke check (no response bodies or URLs logged).

Run only via the owner-approved main-branch workflow for live access. The
offline test suite replaces the network opener with synthetic HTTP bodies.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import os
import re

from indodatakit import __version__
from indodatakit.bps import (
    ATTRIBUTION,
    DOCUMENTATION_URL,
    TERMS_URL,
    BPSClient,
    BPSError,
    observations,
)

# Complete either bounded catalog or fail: never silently accept truncation.
# 3 domain pages + 1 variable page + 3 period pages + 1 table = at most 8
# requests. No retries; timeout is fixed and the workflow applies an
# independent process time limit in case socket timeouts are insufficient.
CATALOG_PAGES = 3
CATALOG_ITEMS = 1000
REQUEST_TIMEOUT = 20
MAX_REQUESTS = 2 * CATALOG_PAGES + 2


def number_id(value):
    if type(value) not in (int, str) or not re.fullmatch(r"[0-9]{1,16}", str(value)):
        raise ValueError("Invalid catalog ID")
    return str(value)


def verify_provenance(metadata, variable, period):
    """Check the exact key-free provenance shape without logging any fields."""
    expected = {
        "provider": "Badan Pusat Statistik (BPS)",
        "api_version": "v1",
        "indodatakit_version": __version__,
        "attribution": ATTRIBUTION,
        "terms_url": TERMS_URL,
        "documentation_url": DOCUMENTATION_URL,
        "endpoint": (
            "https://webapi.bps.go.id/v1/api/list/model/data/domain/0000"
            f"/var/{variable}/th/{period}"
        ),
        "domain": "0000",
        "variable": variable,
        "period": period,
        "language": "ind",
        "number_mode": "decimal",
        "float_roundtrip_loss_count": 0,
    }
    if not isinstance(metadata, dict) or set(metadata) != set(expected) | {
        "retrieved_at", "response_sha256",
    }:
        raise ValueError("Unexpected provenance fields")
    if any(metadata[key] != value for key, value in expected.items()):
        raise ValueError("Unexpected provenance values")
    if type(metadata["float_roundtrip_loss_count"]) is not int:
        raise ValueError("Invalid float round-trip loss count")
    digest = metadata["response_sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid response digest")
    received = datetime.fromisoformat(metadata["retrieved_at"])
    if received.utcoffset() != timedelta(0) or abs(datetime.now(timezone.utc)-received) > timedelta(minutes=5):
        raise ValueError("Invalid retrieval time")


def verify_observations(payload):
    """Decode all rows, classify values, preserve literals and reject float loss."""
    raw = payload["datacontent"]
    rows = observations(payload, typed=True)
    if not rows or len(rows) != len(raw):
        raise ValueError("Empty table or observation count mismatch")
    counts = Counter()
    decimal_count = 0
    seen = set()
    for row in rows:
        key = row["key"]
        value = row["value"]
        if key in seen or key not in raw or type(value) is not type(raw[key]) or value != raw[key]:
            raise ValueError("Observation key or value mismatch")
        seen.add(key)
        if isinstance(value, Decimal):
            if not value.is_finite():
                raise ValueError("Nonfinite Decimal")
            decimal_count += 1
            kind = "number"
        elif type(value) is int:
            kind = "number"
        elif isinstance(value, str):
            kind = "text"
        elif value is None:
            kind = "null"
        else:
            # Decimal mode must never silently return float (or bool).
            raise ValueError("Unexpected value type in Decimal mode")
        if row["value_kind"] != kind:
            raise ValueError("Invalid observation classification")
        counts[kind] += 1
    return len(rows), counts, decimal_count


def main():
    stage = "initialization"
    try:
        if not os.environ.get("BPS_API_KEY", "").strip():
            print("BPS LIVE SMOKE: FAIL at initialization: BPS_API_KEY missing", flush=True)
            return 1
        client = BPSClient(lang="ind", timeout=REQUEST_TIMEOUT,
                           retries=0, number_mode="decimal")
        print(ATTRIBUTION, flush=True)

        stage = "domains (complete bounded catalog)"
        domains = list(client.iter_domains("prov", max_pages=CATALOG_PAGES,
                                           max_items=CATALOG_ITEMS))
        if not domains:
            raise ValueError("Empty domain catalog")
        print(f"PASS domains: {len(domains)} IDs; complete bounded catalog", flush=True)

        stage = "variables (first page)"
        # next() validates the ENTIRE first page before yielding its first
        # variable. The producer is explicitly closed to prevent further pages.
        iterator = client.iter_variables("0000", max_pages=1000, max_items=100_000)
        try:
            variable = number_id(next(iterator)["var_id"])
        finally:
            iterator.close()
        print("PASS variables: first page metadata and unique IDs checked", flush=True)

        stage = "periods (complete bounded catalog)"
        periods = [number_id(row["th_id"]) for row in client.iter_periods(
            variable, domain="0000", max_pages=CATALOG_PAGES,
            max_items=CATALOG_ITEMS,
        )]
        if not periods:
            raise ValueError("Empty period catalog")
        period = "100" if "100" in periods else periods[0]
        print(f"PASS periods: {len(periods)} IDs; complete bounded catalog", flush=True)

        stage = "provenance"
        table = client.data_with_metadata(variable, period, domain="0000")
        verify_provenance(table["provenance"], variable, period)
        print("PASS provenance: credential-free endpoint, source, UTC time and SHA-256 format",
              flush=True)

        stage = "typed observations / Decimal mode"
        total, counts, decimal_count = verify_observations(table["payload"])
        print(f"PASS typed observations: {total}; number={counts['number']}, "
              f"text={counts['text']}, null={counts['null']}", flush=True)
        print(f"PASS Decimal mode: {decimal_count} fractional/exponent JSON number(s); no float values",
              flush=True)
        if not decimal_count:
            print("NOTE: no fractional/exponent JSON numbers returned; exact Decimal decoding "
                  "is covered by offline fixtures, not demonstrated live.", flush=True)
        print(f"BPS LIVE SMOKE: PASS (at most {MAX_REQUESTS} read-only requests; "
              "no response bodies saved)", flush=True)
        return 0

    except BPSError as exc:
        # Only a fixed stage, numeric HTTP status, or allowlisted local library
        # diagnostics may leave the process; never emit exception text, request
        # URL, provenance contents, response bodies, IDs, or credentials.
        reason = str(exc)
        allowed = {
            "BPS rejected the request or returned an unexpected response",
            "Could not retrieve or decode the BPS response",
            "Unexpected or inconsistent BPS pagination metadata",
            "Unknown or ambiguous BPS observation key",
            "Expected a dynamic table with a datacontent object",
            "BPS catalog ended before the declared final page",
            "BPS page limit exceeded. Raise max_pages to read the full catalog.",
            "BPS item limit exceeded. Raise max_items to read the full catalog.",
            "Duplicate BPS domain identifier in catalog",
            "Duplicate BPS variable identifier in catalog",
            "Duplicate BPS period identifier in catalog",
            "Expected a finite number, text or null BPS observation value",
            "BPS response exceeds 32 MiB. Narrow the request.",
        }
        code = exc.status_code
        if type(code) is int and 100 <= code <= 599:
            safe = f"BPS HTTP {code}"
        else:
            safe = reason if reason in allowed else "API error (details suppressed)"
        print(f"BPS LIVE SMOKE: FAIL at {stage}: {safe}", flush=True)
        return 1
    except Exception:
        # Even malformed data or unexpected exceptions may contain secrets.
        print(f"BPS LIVE SMOKE: FAIL at {stage}: validation failed (details suppressed)",
              flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
