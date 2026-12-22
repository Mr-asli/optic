"""Portable JSON storage for research-monitor snapshots."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .models import ResearchItem, utc_now


def save_snapshot(items: Iterable[ResearchItem], path: Path, *, query: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "source": "arXiv",
        "query": query,
        "count": len(records := [item.to_dict() for item in items]),
        "items": records,
    }
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    return path


def load_snapshot(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("items"), list):
        raise ValueError("Unsupported or invalid research snapshot schema")
    payload["items"] = [ResearchItem.from_dict(item).to_dict() for item in payload["items"]]
    return payload
