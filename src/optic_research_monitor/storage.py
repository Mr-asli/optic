"""Versioned JSON snapshots with validation and crash-safe replacement."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Iterable

from .constants import MAX_SNAPSHOT_BYTES, MAX_SNAPSHOT_ITEMS
from .models import ResearchItem, utc_now

SCHEMA_VERSION = 1

def save_snapshot(items: Iterable[ResearchItem], path: Path, *, query: str, source: str = "multiple") -> Path:
    if not isinstance(query, str):
        raise ValueError("snapshot query must be text")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("snapshot source must be non-empty text")
    records = []
    for item in items:
        if len(records) >= MAX_SNAPSHOT_ITEMS:
            raise ValueError(f"snapshot cannot contain more than {MAX_SNAPSHOT_ITEMS} records")
        if not isinstance(item, ResearchItem):
            raise ValueError("snapshot accepts ResearchItem instances only")
        records.append(item.to_dict())
    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("snapshot contains duplicate research identifiers")
    path = Path(path)
    payload = {"schema_version": SCHEMA_VERSION, "generated_at": utc_now(), "source": source,
               "query": query, "count": len(records), "items": records}
    encoded = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(encoded) > MAX_SNAPSHOT_BYTES:
        raise ValueError("serialized research snapshot exceeds the 20 MB safety limit")
    temporary_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("wb", dir=path.parent, prefix=f".{path.name}.",
                                         suffix=".tmp", delete=False) as handle:
            temporary_name = handle.name
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    except (OSError, TypeError, ValueError, RecursionError) as exc:
        if temporary_name:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
        raise OSError(f"Could not atomically save research snapshot: {exc}") from exc
    return path

def load_snapshot(path: Path) -> dict:
    try:
        with Path(path).open("rb") as handle:
            raw = handle.read(MAX_SNAPSHOT_BYTES + 1)
        if len(raw) > MAX_SNAPSHOT_BYTES:
            raise ValueError("research snapshot exceeds the 20 MB safety limit")
        payload = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(f"Could not read research snapshot: {exc}") from exc
    if (not isinstance(payload, dict) or isinstance(payload.get("schema_version"), bool)
            or payload.get("schema_version") != SCHEMA_VERSION):
        raise ValueError("Unsupported or invalid research snapshot schema")
    if not isinstance(payload.get("items"), list):
        raise ValueError("Snapshot items must be an array")
    if len(payload["items"]) > MAX_SNAPSHOT_ITEMS:
        raise ValueError(f"snapshot cannot contain more than {MAX_SNAPSHOT_ITEMS} records")
    items = [ResearchItem.from_dict(item).to_dict() for item in payload["items"]]
    ids = [item["id"] for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("Snapshot contains duplicate research identifiers")
    count = payload.get("count", len(items))
    if isinstance(count, bool) or not isinstance(count, int) or count != len(items):
        raise ValueError("Snapshot count does not match its item list")
    if not isinstance(payload.get("generated_at"), str) or not isinstance(payload.get("query", ""), str):
        raise ValueError("Snapshot generated_at and query fields must be text")
    if not isinstance(payload.get("source"), str) or not payload["source"].strip():
        raise ValueError("Snapshot source must be non-empty text")
    payload["count"] = len(items)
    payload["items"] = items
    return payload
