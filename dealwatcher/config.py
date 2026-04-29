from __future__ import annotations

import os
from pathlib import Path

import yaml

from .models import Deal, StallThresholds

DEFAULT_DEALS_PATH = Path(os.environ.get("DEALWATCH_DEALS", "deals.yaml"))
DEFAULT_VOICE_PATH = Path(os.environ.get("DEALWATCH_VOICE", "voice.md"))
DEFAULT_CACHE_PATH = Path(os.environ.get("DEALWATCH_CACHE", ".dealwatch_cache.json"))


def load_deals(path: Path | str = DEFAULT_DEALS_PATH) -> list[Deal]:
    raw = yaml.safe_load(Path(path).read_text())
    defaults = StallThresholds(**(raw.get("defaults", {}).get("stall_days", {}) or {}))

    deals: list[Deal] = []
    for entry in raw.get("deals", []):
        deals.append(
            Deal(
                id=entry["id"],
                name=entry["name"],
                counterparty=entry.get("counterparty", entry["name"]),
                stage=entry.get("stage", "unknown"),
                keywords=list(entry.get("keywords", [])),
                contacts=list(entry.get("contacts", [])),
                drive_query=entry.get("drive_query"),
                stall_days=StallThresholds.from_dict(entry.get("stall_days"), defaults),
            )
        )
    return deals


def load_voice(path: Path | str = DEFAULT_VOICE_PATH) -> str:
    p = Path(path)
    return p.read_text() if p.exists() else ""
