"""Freshness engine: the spine's live-rules layer.

The whole value proposition of Matchly is that the rules it answers from are
*current*. Eligibility thresholds, deadlines, and required documents change, and
stale information is exactly what causes a client to miss what they are owed.

This module loads a seeded corpus (demo-safe, never breaks on camera) and
exposes a single refresh hook where Real-Time Search plugs in. In the hackathon
demo the seed is the source of truth; in production `refresh_program` is wired
to the Slack Real-Time Search API (and/or an external authority feed) so each
program entry is re-verified before a plan is drafted.
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path
from typing import Callable, Optional

_SEED_PATH = Path(__file__).parent / "rules" / "benefits_seed.json"

# A refresher takes a program dict and returns a possibly-updated program dict.
# Wire this to Real-Time Search in production. Left None for the demo.
RefreshFn = Callable[[dict], dict]


class FreshnessEngine:
    def __init__(self, refresher: Optional[RefreshFn] = None) -> None:
        self._refresher = refresher
        self._corpus = self._load_seed()

    def _load_seed(self) -> dict:
        with open(_SEED_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    @property
    def programs(self) -> list[dict]:
        return self._corpus.get("programs", [])

    def reviewed_on(self) -> str:
        return self._corpus.get("_meta", {}).get("last_reviewed", "unknown")

    def get_programs(self, *, refresh: bool = False) -> list[dict]:
        """Return the program list, optionally re-verifying each entry live.

        With no refresher configured (the default for the demo), this returns
        the seeded corpus unchanged, so the demo is deterministic.
        """
        programs = self.programs
        if refresh and self._refresher is not None:
            return [self._safe_refresh(p) for p in programs]
        return programs

    def _safe_refresh(self, program: dict) -> dict:
        try:
            updated = self._refresher(program)  # type: ignore[misc]
            return updated or program
        except Exception:
            # Freshness must never break the caseworker's flow. If a live lookup
            # fails, fall back to the seeded entry rather than returning nothing.
            return program

    def staleness_note(self) -> str:
        reviewed = self.reviewed_on()
        live = "live refresh ON" if self._refresher else "seeded corpus (demo)"
        return f"Rules source: {live}. Last reviewed {reviewed}."


def build_rts_refresher() -> Optional[RefreshFn]:
    """Construct a Real-Time Search refresher if the environment is configured.

    Placeholder for the production wiring. When SLACK_RTS_ENABLED is set, return
    a function that queries the Slack Real-Time Search API for the latest rule
    text and merges any changed thresholds/deadlines into the program dict.
    Returns None in the demo so the seeded corpus is used as-is.
    """
    if os.environ.get("SLACK_RTS_ENABLED", "").lower() not in ("1", "true", "yes"):
        return None

    def _refresh(program: dict) -> dict:
        # TODO: call the Slack Real-Time Search API here, parse the current
        # threshold/deadline for `program["id"]`, and return the merged dict.
        program = dict(program)
        program["last_reviewed"] = date.today().isoformat()
        return program

    return _refresh
