"""Navi's skills, registered as tools.

The Slack Agent Kit lets you register a tool with a simple decorator and the
agent framework (Claude Agent SDK / Pydantic AI / OpenAI Agents SDK) calls it.
We mirror that with a tiny local `@tool` registry so the logic is framework-
independent and testable on its own. When you run `slack create agent` and pick
a template, each function below maps directly onto that template's tool hook;
the bodies port unchanged because they only depend on the spine.

Benefits Finder is the hero skill, implemented end to end with a transparent,
explainable eligibility matcher. Job Match and Launch share the same spine and
the same card format, with focused logic to extend after the hero is solid.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from spine import (
    ActionPlan,
    ClientSnapshot,
    FreshnessEngine,
    PlanItem,
)


# --------------------------------------------------------------------------- #
# Minimal tool registry (mirrors the Agent Kit @tool decorator convention)
# --------------------------------------------------------------------------- #

@dataclass
class Tool:
    name: str
    description: str
    fn: Callable[..., ActionPlan]


REGISTRY: dict[str, Tool] = {}


def tool(name: str, description: str):
    def wrap(fn: Callable[..., ActionPlan]) -> Callable[..., ActionPlan]:
        REGISTRY[name] = Tool(name=name, description=description, fn=fn)
        return fn
    return wrap


# --------------------------------------------------------------------------- #
# Hero skill: Benefits Finder
# --------------------------------------------------------------------------- #

def _eligibility_reason(program: dict, snap: ClientSnapshot) -> tuple[bool, str]:
    """Evaluate one program against the snapshot.

    Returns (matched, plain-language reason). Every rule is explicit so the
    caseworker can see *why* something matched and trust or override it.
    """
    rules = program.get("eligibility", {})
    reasons: list[str] = []

    cap = rules.get("max_monthly_income_per_person")
    if cap is not None:
        if snap.income_per_person > cap:
            return False, (
                f"income per person (~{snap.income_per_person:,.0f}) is above the "
                f"~{cap:,.0f} ceiling"
            )
        reasons.append(f"income per person ~{snap.income_per_person:,.0f} is within ~{cap:,.0f}")

    if rules.get("requires_children") and not snap.has_children:
        return False, "program requires a child in the household"
    if rules.get("requires_children"):
        reasons.append("household includes a child")

    min_age = rules.get("min_age")
    if min_age is not None:
        if snap.age is None:
            return False, f"needs age on file (program starts at {min_age})"
        if snap.age < min_age:
            return False, f"client is under the minimum age of {min_age}"
        reasons.append(f"age {snap.age} meets the {min_age}+ requirement")

    max_age = rules.get("max_age")
    if max_age is not None and snap.age is not None and snap.age > max_age:
        return False, f"client is over the maximum age of {max_age}"

    statuses = rules.get("employment_status")
    if statuses:
        if snap.employment_status not in statuses:
            return False, (
                f"program is for {' or '.join(statuses)}; "
                f"client is {snap.employment_status}"
            )
        reasons.append(f"employment status ({snap.employment_status}) qualifies")

    if rules.get("residency_required") and not snap.residency:
        return False, "residency not confirmed"

    if not reasons:
        reasons.append("meets the listed criteria")
    return True, "; ".join(reasons)


@tool(
    name="benefits_finder",
    description=(
        "Given a client snapshot, find the benefit and entitlement programs they "
        "likely qualify for, with the exact documents needed and the deadline."
    ),
)
def benefits_finder(snap: ClientSnapshot, freshness: FreshnessEngine) -> ActionPlan:
    programs = freshness.get_programs(refresh=True)
    items: list[PlanItem] = []

    for program in programs:
        matched, reason = _eligibility_reason(program, snap)
        if matched:
            items.append(
                PlanItem(
                    title=program["name"],
                    reason=f"Likely qualifies: {reason}.",
                    needs=program.get("documents", []),
                    deadline=str(program.get("apply_deadline", "rolling")),
                    meta=f"processing: {program.get('typical_processing', 'varies')}",
                )
            )

    headline = (
        f"{len(items)} program{'s' if len(items) != 1 else ''} the client may be owed"
        if items
        else "no clear matches yet"
    )
    return ActionPlan(
        skill="Benefits Finder",
        headline=headline,
        client_summary=snap.summary_line(),
        items=items,
        freshness_note=freshness.staleness_note(),
        empty_message=(
            "No programs matched on the current snapshot. Confirm income, "
            "household size, and whether there are children, then re-run."
        ),
    )


# --------------------------------------------------------------------------- #
# Supporting skill: Job Match (shares the spine + card; extend after the hero)
# --------------------------------------------------------------------------- #

@tool(
    name="job_match",
    description=(
        "Map the client's experience to current openings and the certifications "
        "needed to close any gap."
    ),
)
def job_match(snap: ClientSnapshot, freshness: FreshnessEngine) -> ActionPlan:
    # Supporting skill: in the hero-first build this returns a clear scaffold
    # plan. Production wires this to a partner job board via MCP and live
    # postings via Real-Time Search, then fills `items` with real matches.
    item = PlanItem(
        title="Live job matching (wiring in progress)",
        reason=(
            "This skill shares Navi's client snapshot and approval gate. Connect "
            "a partner job board (MCP) and live postings (Real-Time Search) to "
            "populate openings that exist today."
        ),
        needs=["partner job-board connection", "client skills detail in snapshot"],
        deadline="n/a",
        meta="supporting skill",
    )
    return ActionPlan(
        skill="Job Match",
        headline="ready on the spine, data source pending",
        client_summary=snap.summary_line(),
        items=[item],
        freshness_note=freshness.staleness_note(),
    )


# --------------------------------------------------------------------------- #
# Supporting skill: Launch (small-business formation)
# --------------------------------------------------------------------------- #

@tool(
    name="launch",
    description=(
        "For a client ready to start a business, return the current checklist of "
        "registrations, licenses, and filings."
    ),
)
def launch(snap: ClientSnapshot, freshness: FreshnessEngine) -> ActionPlan:
    item = PlanItem(
        title="Formation checklist (wiring in progress)",
        reason=(
            "Shares the spine with the other skills. Connect the current "
            "registration and licensing requirements via Real-Time Search to "
            "produce a step-by-step filing checklist."
        ),
        needs=["jurisdiction confirmed", "business type from goal notes"],
        deadline="n/a",
        meta="supporting skill",
    )
    return ActionPlan(
        skill="Launch",
        headline="ready on the spine, data source pending",
        client_summary=snap.summary_line(),
        items=[item],
        freshness_note=freshness.staleness_note(),
    )
