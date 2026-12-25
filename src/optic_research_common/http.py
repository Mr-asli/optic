"""Defensive bounded HTTP JSON transport for fixed public research APIs."""
from __future__ import annotations

import http.client
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from typing import Any

MAX_RESPONSE_BYTES = 5 * 1024 * 1024
_TRANSIENT = {429, 500, 502, 503, 504}


class ResearchHTTPError(RuntimeError):
    """A bounded, sanitized failure when fetching public research metadata."""


def _retry_delay(value: str | None, attempt: int) -> float:
    if value:
        try:
            return min(8.0, max(0.0, float(value)))
        except ValueError:
            try:
                target = parsedate_to_datetime(value)
                if target.tzinfo is None:
                    target = target.replace(tzinfo=timezone.utc)
                return min(8.0, max(0.0, (target - datetime.now(timezone.utc)).total_seconds()))
            except (TypeError, ValueError, OverflowError):
                pass
    return min(8.0, 0.5 * (2 ** attempt))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl) -> None:
        return None


_ALLOWED_HOSTS = {"api.openalex.org", "api.semanticscholar.org", "api.crossref.org"}


def get_json(url: str, *, timeout: float = 20.0, headers: dict[str, str] | None = None,
             max_bytes: int = MAX_RESPONSE_BYTES, retries: int = 2) -> dict[str, Any]:
    if not isinstance(url, str) or not url.startswith("https://") or len(url) > 8_192:
        raise ValueError("research API URL must be a bounded HTTPS URL")
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("research API URL contains an invalid authority or port") from exc
    if (parsed.hostname not in _ALLOWED_HOSTS or parsed.username or parsed.password
            or parsed.fragment or port not in (None, 443)):
        raise ValueError("research API requests are restricted to approved public metadata hosts on HTTPS port 443")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be between 0.1 and 180 seconds")
    try:
        timeout_value = float(timeout)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError("timeout must be between 0.1 and 180 seconds") from exc
    if not math.isfinite(timeout_value) or not 0.1 <= timeout_value <= 180:
        raise ValueError("timeout must be between 0.1 and 180 seconds")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or not 1 <= max_bytes <= MAX_RESPONSE_BYTES:
        raise ValueError("max_bytes must be between 1 byte and 5 MB")
    if isinstance(retries, bool) or not isinstance(retries, int) or not 0 <= retries <= 3:
        raise ValueError("retries must be between zero and three")
    request_headers = {
        "Accept": "application/json",
        "User-Agent": "OPTIC-Research/0.6.5 (+https://github.com/Mr-asli/optic; read-only)",
    }
    if headers is not None:
        if not isinstance(headers, dict) or len(headers) > 16:
            raise ValueError("HTTP headers must be a mapping with at most 16 entries")
        forbidden_headers = {
            "host", "connection", "content-length", "transfer-encoding",
            "proxy-authorization", "cookie",
        }
        seen_headers: set[str] = set()
        for key, value in headers.items():
            if (not isinstance(key, str) or not isinstance(value, str)
                    or len(key) > 128 or len(value) > 2_048
                    or not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", key)
                    or any(ord(char) < 32 or ord(char) == 127 for char in value)
                    or key.lower() in forbidden_headers or key.lower() in seen_headers):
                raise ValueError("HTTP headers contain an invalid, unsafe, or oversized entry")
            seen_headers.add(key.lower())
            request_headers[key] = value
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, headers=request_headers, method="GET")
        try:
            opener = urllib.request.build_opener(_NoRedirect)
            with opener.open(request, timeout=timeout_value) as response:
                raw = response.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raise ResearchHTTPError("research API response exceeded the configured size limit")
            try:
                value = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
                raise ResearchHTTPError("research API returned invalid JSON") from exc
            if not isinstance(value, dict):
                raise ResearchHTTPError("research API returned an unexpected JSON structure")
            return value
        except urllib.error.HTTPError as exc:
            if exc.code in _TRANSIENT and attempt < retries:
                delay = _retry_delay(exc.headers.get("Retry-After") if exc.headers else None, attempt)
                time.sleep(delay)
                continue
            if exc.code == 429:
                message = "research API rate limit reached after bounded retries"
            elif exc.code == 404:
                message = "research API endpoint or resource was not found"
            elif exc.code in {401, 403}:
                message = "research API authentication or permission was rejected"
            elif exc.code in _TRANSIENT:
                message = f"research API remained unavailable (HTTP {exc.code})"
            else:
                message = f"research API request failed (HTTP {exc.code})"
            raise ResearchHTTPError(message) from exc
        except ResearchHTTPError:
            raise
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            if attempt < retries:
                time.sleep(min(8.0, 0.5 * (2 ** attempt)))
                continue
            raise ResearchHTTPError(f"research API network request failed ({type(exc).__name__})") from exc
    raise ResearchHTTPError("research API request exhausted its bounded retry attempts")


def checked_limit(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    return value


def checked_query(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError("query must be non-empty text of at most 512 characters")
    return value.strip()
