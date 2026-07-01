"""Client snapshot: the spine component that lets a caseworker describe a
person once and have every skill (Benefits Finder, Job Match, Launch) run on
the same picture.

In a real deployment the snapshot is built up over a thread as the caseworker
talks to Navi, and persisted per Slack thread. Here it is a plain dataclass so
the spine is testable without Slack attached.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class ClientSnapshot:
    """A privacy-conscious summary of one client's situation.

    Use a non-identifying reference (e.g. a case number), never a real name,
    in anything that gets logged or sent to an external search.
    """

    client_ref: str
    household_size: int = 1
    monthly_household_income: float = 0.0
    employment_status: str = "unknown"  # unemployed | underemployed | employed | unknown
    age: Optional[int] = None
    has_children: bool = False
    residency: bool = True
    goal_notes: str = ""  # free text, e.g. "wants to start a catering business"
    tags: list[str] = field(default_factory=list)

    @property
    def income_per_person(self) -> float:
        size = max(self.household_size, 1)
        return self.monthly_household_income / size

    def to_dict(self) -> dict:
        d = asdict(self)
        d["income_per_person"] = round(self.income_per_person, 2)
        return d

    def summary_line(self) -> str:
        parts = [
            f"household of {self.household_size}",
            f"~{self.income_per_person:,.0f}/mo per person",
            self.employment_status,
        ]
        if self.has_children:
            parts.append("has children")
        if self.age is not None:
            parts.append(f"age {self.age}")
        return ", ".join(parts)


def snapshot_from_dict(data: dict) -> ClientSnapshot:
    """Build a snapshot from a loosely-typed dict (e.g. parsed from an LLM)."""
    allowed = {
        "client_ref",
        "household_size",
        "monthly_household_income",
        "employment_status",
        "age",
        "has_children",
        "residency",
        "goal_notes",
        "tags",
    }
    clean = {k: v for k, v in data.items() if k in allowed}
    clean.setdefault("client_ref", "case-unknown")
    return ClientSnapshot(**clean)
