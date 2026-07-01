"""Build a ClientSnapshot from what the caseworker typed.

Two paths, same as the router:
  * A light regex/keyword parser that always runs (no key needed).
  * An optional Claude pass that turns free text into a structured snapshot
    when ANTHROPIC_API_KEY is set.

In production this also reads earlier messages in the thread so the caseworker
describes the client once and every later request reuses it.
"""

from __future__ import annotations

import os
import re

from slack_sdk import WebClient

from spine import ClientSnapshot, snapshot_from_dict


def _parse_keywords(text: str) -> ClientSnapshot:
    t = text.lower()

    # household size
    hh = 1
    m = re.search(r"household of (\d+)|family of (\d+)|(\d+)\s+people", t)
    if m:
        hh = int(next(g for g in m.groups() if g))

    # monthly income (require a money cue so we never grab the age, etc.)
    income = 0.0
    raw = text.replace(",", "")
    m = re.search(
        r"\$\s*(\d{3,})"
        r"|(\d{3,})\s*(?:/mo|/month|per month|a month|monthly|income)",
        raw,
        flags=re.IGNORECASE,
    )
    if m:
        income = float(next(g for g in m.groups() if g))

    # employment
    status = "unknown"
    if "unemployed" in t or "lost her job" in t or "lost his job" in t or "laid off" in t:
        status = "unemployed"
    elif "part-time" in t or "underemployed" in t or "part time" in t:
        status = "underemployed"
    elif "employed" in t or "working" in t:
        status = "employed"

    # age
    age = None
    m = re.search(r"age (\d{1,3})|(\d{1,3}) years old|aged (\d{1,3})", t)
    if m:
        age = int(next(g for g in m.groups() if g))

    has_children = any(w in t for w in ["child", "children", "kid", "son", "daughter", "mother", "father", "parent"])

    return ClientSnapshot(
        client_ref="case-from-thread",
        household_size=hh,
        monthly_household_income=income,
        employment_status=status,
        age=age,
        has_children=has_children,
        residency=True,
        goal_notes=text.strip(),
    )


def _parse_with_claude(text: str) -> ClientSnapshot | None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
        import json

        client = anthropic.Anthropic()
        msg = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=300,
            system=(
                "Extract a client snapshot from the caseworker's text. Reply with "
                "ONLY a JSON object, no prose, with keys: client_ref (string, a "
                "non-identifying case ref), household_size (int), "
                "monthly_household_income (number), employment_status (one of "
                "unemployed|underemployed|employed|unknown), age (int or null), "
                "has_children (bool), residency (bool), goal_notes (string)."
            ),
            messages=[{"role": "user", "content": text}],
        )
        raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return snapshot_from_dict(json.loads(raw))
    except Exception:
        return None


def snapshot_from_thread(
    text: str,
    client: WebClient | None = None,
    channel_id: str | None = None,
    thread_ts: str | None = None,
) -> ClientSnapshot:
    # The thread-history read goes here in production; for now we parse the
    # latest message. Claude path first when available, keyword fallback always.
    return _parse_with_claude(text) or _parse_keywords(text)
