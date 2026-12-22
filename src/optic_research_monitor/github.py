"""Optional, narrowly scoped GitHub Issue publisher for research notifications."""
from __future__ import annotations

import hashlib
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

class GitHubPublishError(RuntimeError):
    """Raised when the optional GitHub notification integration fails."""

def _request(url: str, token: str, *, method: str = "GET", payload: dict[str, Any] | None = None, timeout: float = 20.0) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=body, method=method, headers={
        "Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "OPTIC-Research-Monitor/0.2",
        **({"Content-Type": "application/json"} if body is not None else {}),
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise GitHubPublishError("GitHub API response exceeded the 2 MB safety limit")
        result = json.loads(raw.decode("utf-8")) if raw else {}
        if not isinstance(result, dict):
            raise GitHubPublishError("GitHub API returned an unexpected JSON shape")
        return result
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise GitHubPublishError(f"GitHub API request failed: {exc}") from exc

def _marker(item_id: str) -> str:
    versioned = re.fullmatch(r"(.+?)v\d+", item_id)
    stable_id = item_id
    if versioned:
        candidate = versioned.group(1)
        if re.fullmatch(r"\d{4}\.\d{4,5}", candidate) or re.fullmatch(r"[A-Za-z.-]+/\d{7}", candidate):
            stable_id = candidate
    digest = hashlib.sha256(stable_id.encode("utf-8")).hexdigest()[:20]
    return f"<!-- optic-signal:{digest} -->"

def _safe_quote(value: str, limit: int) -> str:
    value = value[:limit].replace("\x00", "")
    return "\n".join("> " + line[:500] for line in value.splitlines()) or "> (not provided)"


def _safe_inline(value: str, limit: int) -> str:
    return re.sub(r"\s+", " ", value.replace("\x00", "")).strip()[:limit]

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
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 0 < timeout <= 180:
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
            f"**Canonical record:** {item.get('url', '')}\n\n"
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
