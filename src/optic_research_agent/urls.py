"""Shared URL identity policy for Research Agent evidence records."""
from __future__ import annotations

import unicodedata
from urllib.parse import urlsplit, urlunsplit


def canonical_url(url: str) -> str:
    """Return the existing HTTP(S) identity form without rewriting source evidence.

    The policy intentionally matches the Research Agent's original implementation:
    lowercase scheme and netloc, strip trailing path slashes, and remove fragments.
    Query strings remain unchanged.
    """
    if not isinstance(url, str):
        raise ValueError("research item URL must be HTTP(S) without embedded credentials")
    if any(char.isspace() or unicodedata.category(char) == "Cc" for char in url):
        raise ValueError("research item URL must not contain raw whitespace or control characters")
    try:
        parts = urlsplit(url)
        hostname = parts.hostname
        username = parts.username
        password = parts.password
    except ValueError as exc:
        raise ValueError("research item URL must be HTTP(S) without embedded credentials") from exc
    if parts.scheme not in {"http", "https"} or not hostname or username or password:
        raise ValueError("research item URL must be HTTP(S) without embedded credentials")
    try:
        _ = parts.port
    except ValueError as exc:
        raise ValueError("research item URL has an invalid port") from exc
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, ""))
