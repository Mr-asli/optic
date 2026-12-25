"""Optional, narrowly scoped GitHub Issue publisher for research notifications."""
from __future__ import annotations

import hashlib
import html
import http.client
import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .constants import MAX_SNAPSHOT_ITEMS
from .models import ResearchItem

API = "https://api.github.com"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so the GitHub bearer token cannot cross origins."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class GitHubPublishError(RuntimeError):
    """Raised when the optional GitHub notification integration fails."""

def _request(url: str, token: str, *, method: str = "GET", payload: dict[str, Any] | None = None, timeout: float = 20.0) -> dict[str, Any]:
    if not isinstance(token, str) or not token.strip() or len(token) > 4_096 or any(ord(char) < 32 or ord(char) == 127 for char in token):
        raise ValueError("a bounded GitHub token is required")
    if not isinstance(url, str) or len(url) > 8_192:
        raise ValueError("GitHub API URL must be bounded text")
    parsed = urllib.parse.urlsplit(url)
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("GitHub API URL contains an invalid port") from exc
    if parsed.scheme != "https" or parsed.hostname != "api.github.com" or port not in (None, 443):
        raise ValueError("GitHub publisher is restricted to the official HTTPS API origin")
    if parsed.username or parsed.password or parsed.fragment:
        raise ValueError("GitHub API URL must not contain credentials or a fragment")
    if not isinstance(method, str) or method not in {"GET", "POST"}:
        raise ValueError("unsupported GitHub API method")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be greater than zero and at most 180 seconds")
    try:
        timeout = float(timeout)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError("timeout must be greater than zero and at most 180 seconds") from exc
    if not math.isfinite(timeout) or not 0 < timeout <= 180:
        raise ValueError("timeout must be greater than zero and at most 180 seconds")
    try:
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8") if payload is not None else None
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("GitHub API payload must be finite JSON data") from exc
    if body is not None and len(body) > 1_000_000:
        raise ValueError("GitHub API request payload exceeded the 1 MB safety limit")
    request = urllib.request.Request(url, data=body, method=method, headers={
        "Accept": "application/vnd.github+json", "Authorization": f"Bearer {token.strip()}",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "OPTIC-Research-Monitor/0.6.5",
        **({"Content-Type": "application/json"} if body is not None else {}),
    })
    try:
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(request, timeout=float(timeout)) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise GitHubPublishError("GitHub API response exceeded the 2 MB safety limit")
        result = json.loads(raw.decode("utf-8")) if raw else {}
        if not isinstance(result, dict):
            raise GitHubPublishError("GitHub API returned an unexpected JSON shape")
        return result
    except urllib.error.HTTPError as exc:
        # Includes 3xx rejected by _NoRedirect; never expose response bodies or credentials.
        raise GitHubPublishError(f"GitHub API request was not accepted (HTTP {exc.code})") from exc
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise GitHubPublishError(f"GitHub API request failed ({type(exc).__name__})") from exc

def _marker(item_id: str) -> str:
    versioned = re.fullmatch(r"(.+?)v\d+", item_id)
    stable_id = item_id
    if versioned:
        candidate = versioned.group(1)
        if re.fullmatch(r"\d{4}\.\d{4,5}", candidate) or re.fullmatch(r"[A-Za-z.-]+/\d{7}", candidate):
            stable_id = candidate
    digest = hashlib.sha256(stable_id.encode("utf-8")).hexdigest()[:20]
    return f"<!-- optic-signal:{digest} -->"

def _escape_untrusted_markdown(value: str) -> str:
    """Render external metadata as inert text, not Markdown, HTML or mentions."""
    escaped = html.escape(value, quote=True)
    escaped = re.sub(r"([\\`*_{}\[\]()#+\-.!|>~])", r"\\\1", escaped)
    return escaped.replace("@", "@\u200b")


def _safe_quote(value: str, limit: int) -> str:
    if not isinstance(value, str):
        value = str(value)
    value = value[:limit].replace("\x00", "")
    lines = [_escape_untrusted_markdown(line[:500]) for line in value.splitlines()]
    return "\n".join("> " + line for line in lines) or "> (not provided)"


def _safe_inline(value: str, limit: int) -> str:
    if not isinstance(value, str):
        value = str(value)
    normalized = re.sub(r"\s+", " ", value.replace("\x00", "")).strip()[:limit]
    return _escape_untrusted_markdown(normalized)

def _safe_http_link(value: str) -> str:
    """Render a validated external HTTP(S) URL as an inertly delimited link."""
    try:
        parsed = urllib.parse.urlsplit(value)
        _ = parsed.port
    except (TypeError, ValueError):
        return "`invalid source URL`"
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or any(ord(char) < 32 or char.isspace() for char in value)):
        return "`invalid source URL`"
    # Parentheses and angle/bracket delimiters are percent-encoded so an
    # untrusted URL cannot terminate the Markdown autolink or add a new link.
    encoded = urllib.parse.quote(value, safe=":/?#@!$&'*,;=%._-~")
    return f"<{html.escape(encoded, quote=True)}>"

def publish_snapshot(snapshot: dict[str, Any], *, repository: str, token: str, min_score: int = 50, max_issues: int = 5, timeout: float = 20.0) -> dict[str, int]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("repository must have OWNER/REPOSITORY form")
    if not isinstance(token, str) or not token.strip():
        raise ValueError("a GitHub token is required for publishing")
    token = token.strip()
    if isinstance(min_score, bool) or not isinstance(min_score, int) or not 0 <= min_score <= 100:
        raise ValueError("min_score must be an integer from 0 to 100")
    if isinstance(max_issues, bool) or not isinstance(max_issues, int) or not 1 <= max_issues <= 20:
        raise ValueError("max_issues must be an integer from 1 to 20")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be greater than 0 and at most 180 seconds")
    try:
        timeout = float(timeout)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError("timeout must be greater than 0 and at most 180 seconds") from exc
    if not math.isfinite(timeout) or not 0 < timeout <= 180:
        raise ValueError("timeout must be greater than 0 and at most 180 seconds")
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("items"), list):
        raise ValueError("snapshot must contain an items array")
    if len(snapshot["items"]) > MAX_SNAPSHOT_ITEMS:
        raise ValueError(f"publisher cannot process more than {MAX_SNAPSHOT_ITEMS} records")
    items = [ResearchItem.from_dict(item).to_dict() for item in snapshot["items"]]
    ids = [item["id"] for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("publisher snapshot contains duplicate research identifiers")
    items = [item for item in items if item["relevance_score"] >= min_score]
    items.sort(key=lambda item: (int(item.get("relevance_score", 0)), str(item.get("published", ""))), reverse=True)
    if not items:
        return {"created": 0, "skipped_duplicates": 0, "eligible": 0}
    search_query = urllib.parse.urlencode({"q": f'repo:{repository} is:issue "optic-signal"', "per_page": 100})
    found = _request(f"{API}/search/issues?{search_query}", token, timeout=timeout)
    existing_issues = found.get("items")
    if not isinstance(existing_issues, list):
        raise GitHubPublishError("GitHub search response did not contain an issue list")
    existing_bodies = [issue.get("body", "") for issue in existing_issues if isinstance(issue, dict)]
    created = skipped = 0
    for item in items:
        if created >= max_issues:
            break
        marker = _marker(str(item["id"]))
        fingerprint = marker[5:-4]
        if any(isinstance(body, str) and fingerprint in body for body in existing_bodies):
            skipped += 1
            continue
        title = _safe_inline(str(item.get("title", "Untitled research signal")), 180) or "Untitled research signal"
        source_name = _safe_inline(str(item.get("source", "unknown")), 80) or "unknown"
        published = _safe_inline(str(item.get("published", "unknown")), 80) or "unknown"
        authors = _safe_inline(", ".join(item.get("authors", [])), 1_000) or "Not supplied"
        matched_terms = _safe_inline(", ".join(item.get("relevance_reasons", [])), 1_000) or "None"
        score = int(item.get("relevance_score", 0))
        body = (
            f"{marker}\nSignal fingerprint: `{marker[5:-4]}`\n\n## Research signal\n\n"
            f"**Source:** {source_name}  \n"
            f"**Published:** {published}  \n"
            f"**Authors:** {authors}  \n"
            f"**Triage score:** {score}/100 (keyword match only; not scientific validation)\n\n"
            f"**Canonical record:** {_safe_http_link(str(item.get('url', '')))}\n\n"
            f"### Abstract (untrusted source text)\n{_safe_quote(str(item.get('summary', '')), 5000)}\n\n"
            f"### Matched terms\n{matched_terms}\n\n"
            "---\nThis issue was generated by the optional read-only OPTIC Research Monitor. "
            "Review the source paper and evidence before proposing any project change. "
            "No code, memory, branch, commit, or pull request was modified.\n"
        )
        _request(f"{API}/repos/{repository}/issues", token, method="POST",
                 payload={"title": f"[Research signal] {title}", "body": body}, timeout=timeout)
        existing_bodies.append(body)
        created += 1
    return {"created": created, "skipped_duplicates": skipped, "eligible": len(items)}
