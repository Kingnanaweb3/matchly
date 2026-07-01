"""Matchly trust spine: built once, used by every skill.

Components:
  snapshot   - the client described once, reused across skills
  freshness  - the live-rules engine (Real-Time Search hook + seeded corpus)
  cards      - the shared action-plan card format with the approval gate
"""

from .snapshot import ClientSnapshot, snapshot_from_dict
from .freshness import FreshnessEngine, build_rts_refresher
from .cards import ActionPlan, PlanItem, build_plan_blocks, plan_to_text

__all__ = [
    "ClientSnapshot",
    "snapshot_from_dict",
    "FreshnessEngine",
    "build_rts_refresher",
    "ActionPlan",
    "PlanItem",
    "build_plan_blocks",
    "plan_to_text",
]
