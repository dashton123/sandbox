"""Runtime configuration. Reads from env, falls back to sensible defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str
    source: str  # "fixture" | "google"
    lead_minutes: int
    vips: frozenset[str]
    state_db: Path
    fixture_dir: Path
    model: str

    @classmethod
    def from_env(cls) -> "Settings":
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        vips_raw = os.environ.get("BRIEF_VIPS", "ginni,eric,elad")
        vips = frozenset(v.strip().lower() for v in vips_raw.split(",") if v.strip())
        return cls(
            anthropic_api_key=key,
            source=os.environ.get("BRIEF_SOURCE", "fixture"),
            lead_minutes=int(os.environ.get("BRIEF_LEAD_MINUTES", "30")),
            vips=vips,
            state_db=Path(os.environ.get("BRIEF_STATE_DB", ".brief_state.sqlite")),
            fixture_dir=Path(os.environ.get("BRIEF_FIXTURE_DIR", "fixtures")),
            model=os.environ.get("BRIEF_MODEL", "claude-opus-4-7"),
        )

    def is_vip(self, person_email_or_name: str) -> bool:
        s = person_email_or_name.lower()
        return any(v in s for v in self.vips)
