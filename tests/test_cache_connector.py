import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dealwatcher.connectors import CacheConnector
from dealwatcher.models import Deal, StallThresholds


def _deal():
    return Deal(id="apollo", name="Apollo", counterparty="Apollo", stage="diligence",
                keywords=["apollo"], stall_days=StallThresholds())


def _write(path: Path, signals: list[dict]):
    path.write_text(json.dumps({"signals": signals}))


def test_cache_filters_by_window(tmp_path: Path):
    cache = tmp_path / "c.json"
    old = (datetime.now(timezone.utc) - timedelta(days=100)).isoformat()
    fresh = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    _write(cache, [
        {"deal_id": "apollo", "channel": "email_in", "when": old, "summary": "old"},
        {"deal_id": "apollo", "channel": "email_in", "when": fresh, "summary": "fresh"},
    ])

    sigs = CacheConnector(cache).fetch([_deal()], days_back=30)
    assert [s.summary for s in sigs] == ["fresh"]


def test_cache_attributes_by_keyword_when_deal_id_missing(tmp_path: Path):
    cache = tmp_path / "c.json"
    fresh = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    _write(cache, [
        {"channel": "email_in", "when": fresh, "summary": "Apollo deal update", "snippet": ""},
        {"channel": "email_in", "when": fresh, "summary": "unrelated thing"},
    ])

    sigs = CacheConnector(cache).fetch([_deal()], days_back=30)
    assert len(sigs) == 1
    assert sigs[0].deal_id == "apollo"


def test_cache_missing_file_returns_empty(tmp_path: Path):
    sigs = CacheConnector(tmp_path / "nope.json").fetch([_deal()], days_back=30)
    assert sigs == []
