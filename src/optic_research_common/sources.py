"""OpenAlex and Semantic Scholar read-only metadata adapters."""
from __future__ import annotations

from datetime import date
import json
import urllib.parse
from typing import Any

from .http import ResearchHTTPError, checked_limit, checked_query, get_json
from .models import ResearchRecord


def _string(value: Any, *, limit: int = 4_000) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def _abstract_from_inverted_index(value: Any) -> str:
    if not isinstance(value, dict) or len(value) > 100_000:
        return ""
    positions: dict[int, str] = {}
    visited = 0
    for word, indices in value.items():
        if not isinstance(word, str) or not isinstance(indices, list):
            continue
        for index in indices:
            visited += 1
            if visited > 100_000:
                return ""
            if isinstance(index, int) and not isinstance(index, bool) and 0 <= index < 100_000:
                positions[index] = word
    return " ".join(positions[key] for key in sorted(positions))[:100_000]


def _date(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return ""


class OpenAlexSource:
    name = "OpenAlex"
    endpoint = "https://api.openalex.org/works"

    def __init__(self, *, api_key: str | None = None, mailto: str | None = None,
                 timeout: float = 20.0) -> None:
        self.api_key = api_key.strip() if isinstance(api_key, str) and api_key.strip() else None
        self.mailto = mailto.strip() if isinstance(mailto, str) and mailto.strip() else None
        self.timeout = timeout

    def search(self, query: str, *, limit: int = 20) -> list[ResearchRecord]:
        query = checked_query(query)
        limit = checked_limit(limit)
        params = {"search": query, "per-page": limit, "sort": "publication_date:desc"}
        if self.mailto:
            params["mailto"] = self.mailto
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else None
        payload = get_json(self.endpoint + "?" + urllib.parse.urlencode(params),
                           timeout=self.timeout, headers=headers)
        results = payload.get("results")
        if not isinstance(results, list):
            raise ResearchHTTPError("OpenAlex response is missing its results array")
        records: list[ResearchRecord] = []
        seen: set[str] = set()
        for item in results[:limit]:
            if not isinstance(item, dict):
                continue
            identifier = _string(item.get("id"), limit=512)
            title = _string(item.get("title") or item.get("display_name"), limit=10_000)
            if not identifier or not title or identifier in seen:
                continue
            seen.add(identifier)
            authors: list[str] = []
            for authorship in item.get("authorships", []) if isinstance(item.get("authorships"), list) else []:
                author = authorship.get("author") if isinstance(authorship, dict) else None
                name = _string(author.get("display_name"), limit=1_000) if isinstance(author, dict) else ""
                if name:
                    authors.append(name)
            location = item.get("primary_location")
            landing = location.get("landing_page_url") if isinstance(location, dict) else ""
            doi = _string(item.get("doi"), limit=512)
            url = landing if isinstance(landing, str) and landing.startswith("https://") else (doi if doi.startswith("https://") else identifier)
            if not url.startswith("https://"):
                continue
            topics: list[str] = []
            for topic in item.get("topics", []) if isinstance(item.get("topics"), list) else []:
                label = _string(topic.get("display_name"), limit=256) if isinstance(topic, dict) else ""
                if label:
                    topics.append(label)
            records.append(ResearchRecord(
                record_id=identifier, title=title,
                abstract=_abstract_from_inverted_index(item.get("abstract_inverted_index")),
                authors=tuple(authors), published_at=_date(item.get("publication_date")),
                updated_at=_date(item.get("publication_date")), url=url, source=self.name,
                categories=tuple(topics[:100]), doi=doi,
            ))
        return records


class SemanticScholarSource:
    name = "Semantic Scholar"
    endpoint = "https://api.semanticscholar.org/graph/v1/paper/search"

    def __init__(self, *, api_key: str | None = None, timeout: float = 20.0) -> None:
        self.api_key = api_key.strip() if isinstance(api_key, str) and api_key.strip() else None
        self.timeout = timeout

    def search(self, query: str, *, limit: int = 20) -> list[ResearchRecord]:
        query = checked_query(query)
        limit = checked_limit(limit)
        fields = "paperId,title,abstract,year,authors,url,publicationDate,externalIds,fieldsOfStudy"
        params = urllib.parse.urlencode({"query": query, "limit": limit, "fields": fields})
        headers = {"x-api-key": self.api_key} if self.api_key else None
        payload = get_json(self.endpoint + "?" + params, timeout=self.timeout, headers=headers)
        items = payload.get("data")
        if not isinstance(items, list):
            raise ResearchHTTPError("Semantic Scholar response is missing its data array")
        records: list[ResearchRecord] = []
        seen: set[str] = set()
        for item in items[:limit]:
            if not isinstance(item, dict):
                continue
            identifier = _string(item.get("paperId"), limit=256)
            title = _string(item.get("title"), limit=10_000)
            if not identifier or not title or identifier in seen:
                continue
            seen.add(identifier)
            authors = tuple(_string(a.get("name"), limit=1_000) for a in item.get("authors", [])
                            if isinstance(a, dict) and _string(a.get("name"), limit=1_000)) if isinstance(item.get("authors"), list) else ()
            url = _string(item.get("url"), limit=2_000) or f"https://www.semanticscholar.org/paper/{identifier}"
            if not url.startswith("https://"):
                url = f"https://www.semanticscholar.org/paper/{identifier}"
            external = item.get("externalIds") if isinstance(item.get("externalIds"), dict) else {}
            doi = _string(external.get("DOI"), limit=256)
            published = _date(item.get("publicationDate"))
            if not published and isinstance(item.get("year"), int) and 1000 <= item["year"] <= 9999:
                published = f"{item['year']:04d}"
            categories = tuple(_string(x, limit=256) for x in item.get("fieldsOfStudy", [])
                               if isinstance(x, str)) if isinstance(item.get("fieldsOfStudy"), list) else ()
            records.append(ResearchRecord(
                record_id=identifier, title=title, abstract=_string(item.get("abstract"), limit=100_000),
                authors=authors, published_at=published, updated_at=published, url=url,
                source=self.name, categories=categories, doi=doi,
            ))
        return records

def parse_crossref_payload(payload: bytes | str | dict[str, Any], *, limit: int = 100) -> list[ResearchRecord]:
    """Parse and validate a Crossref works response without making a network request."""
    limit = checked_limit(limit)
    if isinstance(payload, bytes):
        try:
            value = json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
            raise ResearchHTTPError("Crossref returned invalid JSON") from exc
    elif isinstance(payload, str):
        try:
            value = json.loads(payload)
        except (json.JSONDecodeError, RecursionError) as exc:
            raise ResearchHTTPError("Crossref returned invalid JSON") from exc
    elif isinstance(payload, dict):
        value = payload
    else:
        raise ResearchHTTPError("Crossref payload must be JSON data")
    message = value.get("message") if isinstance(value, dict) else None
    items = message.get("items") if isinstance(message, dict) else None
    if not isinstance(items, list):
        raise ResearchHTTPError("Crossref response is missing its works array")
    if len(items) > 10_000:
        raise ResearchHTTPError("Crossref works array exceeds its record limit")

    def crossref_date(data: Any) -> str:
        parts = data.get("date-parts") if isinstance(data, dict) else None
        if not isinstance(parts, list) or not parts or not isinstance(parts[0], list) or not parts[0]:
            return ""
        try:
            year = int(parts[0][0])
            month = int(parts[0][1]) if len(parts[0]) > 1 else 1
            day = int(parts[0][2]) if len(parts[0]) > 2 else 1
            return date(year, month, day).isoformat()
        except (TypeError, ValueError, OverflowError):
            return ""

    import html
    import re
    records: list[ResearchRecord] = []
    seen: set[str] = set()
    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        doi = _string(item.get("DOI"), limit=256).lower()
        titles = item.get("title")
        title = _string(titles[0], limit=10_000) if isinstance(titles, list) and titles else ""
        if not doi or not title or doi in seen:
            continue
        seen.add(doi)
        authors: list[str] = []
        raw_authors = item.get("author")
        if isinstance(raw_authors, list):
            for author in raw_authors[:200]:
                if isinstance(author, dict):
                    name = " ".join(part for part in (_string(author.get("given"), limit=256),
                                                       _string(author.get("family"), limit=256)) if part)
                    if name:
                        authors.append(name)
        abstract = _string(item.get("abstract"), limit=100_000)
        abstract = " ".join(html.unescape(re.sub(r"<[^>]{0,500}>", " ", abstract)).split())
        subjects = item.get("subject")
        categories = tuple(_string(v, limit=256) for v in subjects[:100] if isinstance(v, str)) if isinstance(subjects, list) else ()
        published = crossref_date(item.get("published"))
        url = f"https://doi.org/{urllib.parse.quote(doi, safe='/:')}"
        records.append(ResearchRecord(
            record_id=f"doi:{doi}", title=title, abstract=abstract,
            authors=tuple(authors), published_at=published,
            updated_at=crossref_date(item.get("updated")) or published,
            url=url, source="Crossref", categories=categories, doi=doi,
        ))
    return records


class CrossrefSource:
    """Crossref REST works search with bounded response and metadata normalization."""
    name = "Crossref"
    endpoint = "https://api.crossref.org/works"

    def __init__(self, *, mailto: str | None = None, timeout: float = 20.0) -> None:
        self.mailto = mailto.strip() if isinstance(mailto, str) and mailto.strip() else None
        self.timeout = timeout

    def search(self, query: str, *, limit: int = 20) -> list[ResearchRecord]:
        query = checked_query(query)
        limit = checked_limit(limit)
        params = {
            "query.bibliographic": query, "rows": limit,
            "select": "DOI,title,author,published,updated,URL,abstract,subject",
            "sort": "published", "order": "desc",
        }
        if self.mailto:
            params["mailto"] = self.mailto
        payload = get_json(self.endpoint + "?" + urllib.parse.urlencode(params), timeout=self.timeout)
        return parse_crossref_payload(payload, limit=limit)
