"""@Navi: the agent brain.

Navi reads a caseworker request, picks one of the registered skills, runs it
against the shared client snapshot, and returns a drafted action plan. It never
makes a determination on its own; it drafts, and the card it returns ends at the
approval gate.

Routing has two paths:
  * Deterministic keyword router (default) — runs with zero API key, so the
    demo always works and is reproducible on camera.
  * Optional Claude router — if ANTHROPIC_API_KEY is set, Navi asks Claude to
    pick the skill and (later) to help structure the snapshot from free text.
    This is the "agent reasoning" path judges look for, kept optional so the
    build is never blocked on credentials.
"""

from __future__ import annotations

import os

from spine import ActionPlan, ClientSnapshot, FreshnessEngine
from agent.tools import REGISTRY  # noqa: F401  (importing registers the tools)
import agent.tools as _tools  # ensures decorators run


SKILL_KEYWORDS = {
    "benefits_finder": [
        "benefit", "entitle", "qualify", "owed", "assistance", "claim",
        "food", "housing", "utility", "credit", "support",
    ],
    "job_match": ["job", "work", "employ", "hiring", "opening", "career", "placement"],
    "launch": ["business", "start", "register", "license", "formation", "llc", "incorporat"],
}

DEFAULT_SKILL = "benefits_finder"


def route_deterministic(request: str) -> str:
    """Pick a skill by keyword overlap. Stable and reproducible."""
    text = (request or "").lower()
    best, best_score = DEFAULT_SKILL, 0
    for skill, words in SKILL_KEYWORDS.items():
        score = sum(1 for w in words if w in text)
        if score > best_score:
            best, best_score = skill, score
    return best


def route_with_claude(request: str) -> str:
    """Ask Claude which skill fits. Falls back to deterministic on any issue."""
    try:
        import anthropic  # imported lazily so it is not a hard dependency
    except Exception:
        return route_deterministic(request)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return route_deterministic(request)

    skills = ", ".join(REGISTRY.keys())
    try:
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=20,
            system=(
                "You route a caseworker's request to exactly one skill. "
                f"Reply with only the skill name, one of: {skills}."
            ),
            messages=[{"role": "user", "content": request}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
        return text if text in REGISTRY else route_deterministic(request)
    except Exception:
        return route_deterministic(request)


class Navi:
    def __init__(self, freshness: FreshnessEngine | None = None, use_llm: bool | None = None):
        self.freshness = freshness or FreshnessEngine()
        # Use the LLM router only when a key is present, unless forced.
        if use_llm is None:
            use_llm = bool(os.environ.get("ANTHROPIC_API_KEY"))
        self.use_llm = use_llm

    def pick_skill(self, request: str) -> str:
        return route_with_claude(request) if self.use_llm else route_deterministic(request)

    def run(self, request: str, snapshot: ClientSnapshot) -> ActionPlan:
        skill_name = self.pick_skill(request)
        skill = REGISTRY.get(skill_name) or REGISTRY[DEFAULT_SKILL]
        return skill.fn(snapshot, self.freshness)
