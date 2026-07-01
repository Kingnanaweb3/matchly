"""Shared action-plan card: the single output format every skill speaks.

One consistent Block Kit structure for Benefits Finder, Job Match, and Launch.
Consistency here is what makes the three skills feel like one teammate, and it
is where the Best UX prize is won. Every plan ends with the approval gate:
nothing reaches a client until the caseworker taps Approve.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PlanItem:
    """One matched option inside a plan (a program, a job, a filing step)."""

    title: str
    reason: str  # why this matched, in plain language
    needs: list[str] = field(default_factory=list)  # documents / steps required
    deadline: str = "rolling"
    meta: str = ""  # e.g. typical processing time


@dataclass
class ActionPlan:
    skill: str  # "Benefits Finder" | "Job Match" | "Launch"
    headline: str
    client_summary: str
    items: list[PlanItem] = field(default_factory=list)
    freshness_note: str = ""
    empty_message: str = "No strong matches yet. Try adding more detail about the client."


def _section(text: str) -> dict:
    return {"type": "section", "text": {"type": "mrkdwn", "text": text}}


def _divider() -> dict:
    return {"type": "divider"}


def build_plan_blocks(plan: ActionPlan) -> list[dict]:
    """Render an ActionPlan into Block Kit blocks, ending with the approval gate."""
    blocks: list[dict] = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": f"{plan.skill}: {plan.headline}"},
        },
        _section(f"*Client:* {plan.client_summary}"),
        _divider(),
    ]

    if not plan.items:
        blocks.append(_section(plan.empty_message))
    else:
        for i, item in enumerate(plan.items, start=1):
            lines = [f"*{i}. {item.title}*", f"_{item.reason}_"]
            if item.needs:
                needs = "\n".join(f"  • {n}" for n in item.needs)
                lines.append(f"*Needs:*\n{needs}")
            footer_bits = [f"*Deadline:* {item.deadline}"]
            if item.meta:
                footer_bits.append(item.meta)
            lines.append("   ".join(footer_bits))
            blocks.append(_section("\n".join(lines)))

    if plan.freshness_note:
        blocks.append({
            "type": "context",
            "elements": [{"type": "mrkdwn", "text": plan.freshness_note}],
        })

    blocks.append(_divider())
    # The approval gate. Navi drafts; the caseworker decides.
    blocks.append(_section(
        ":lock: *Draft for the caseworker.* Nothing is shared with the client "
        "until you approve."
    ))
    blocks.append({
        "type": "actions",
        "block_id": "navi_approval_gate",
        "elements": [
            {
                "type": "button",
                "style": "primary",
                "text": {"type": "plain_text", "text": "Approve for client"},
                "action_id": "navi_approve",
                "value": plan.skill,
            },
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Edit"},
                "action_id": "navi_edit",
                "value": plan.skill,
            },
            {
                "type": "button",
                "style": "danger",
                "text": {"type": "plain_text", "text": "Escalate"},
                "action_id": "navi_escalate",
                "value": plan.skill,
            },
        ],
    })
    return blocks


def plan_to_text(plan: ActionPlan) -> str:
    """Plain-text rendering for the local runner and for logs (no Slack needed)."""
    out = [f"=== {plan.skill}: {plan.headline} ===", f"Client: {plan.client_summary}", ""]
    if not plan.items:
        out.append(plan.empty_message)
    for i, item in enumerate(plan.items, start=1):
        out.append(f"{i}. {item.title}")
        out.append(f"   why: {item.reason}")
        if item.needs:
            out.append("   needs: " + "; ".join(item.needs))
        meta = f"   deadline: {item.deadline}"
        if item.meta:
            meta += f"   ({item.meta})"
        out.append(meta)
        out.append("")
    if plan.freshness_note:
        out.append(plan.freshness_note)
    out.append("")
    out.append("[ Approve for client ]  [ Edit ]  [ Escalate ]   <- caseworker approval gate")
    return "\n".join(out)
