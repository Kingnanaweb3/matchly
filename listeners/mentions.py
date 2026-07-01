"""Listener: @Navi mentioned in a channel.

Streams a thinking status, parses a client snapshot from the thread, runs Navi,
and posts the drafted action-plan card (which ends at the approval gate).
"""

from __future__ import annotations

import re
from logging import Logger

from slack_bolt import BoltContext, Say, SetStatus
from slack_sdk import WebClient

from agent import Navi
from spine import build_plan_blocks
from listeners.snapshot_parse import snapshot_from_thread

navi = Navi()


def handle_app_mention(
    client: WebClient,
    context: BoltContext,
    event: dict,
    logger: Logger,
    say: Say,
    set_status: SetStatus,
) -> None:
    try:
        channel_id = context.channel_id
        text = event.get("text", "")
        thread_ts = event.get("thread_ts") or event["ts"]

        cleaned = re.sub(r"<@[A-Z0-9]+>", "", text).strip()
        if not cleaned:
            say(
                text=(
                    "Hi, I'm Navi. Describe a client and what they need "
                    "(benefits, a job, or starting a business) and I'll draft a "
                    "plan for you to review."
                ),
                thread_ts=thread_ts,
            )
            return

        set_status(
            status="Checking current rules...",
            loading_messages=[
                "Reading the client snapshot...",
                "Matching against current programs...",
                "Drafting a plan for your review...",
            ],
        )

        snapshot = snapshot_from_thread(cleaned, client, channel_id, thread_ts)
        plan = navi.run(cleaned, snapshot)

        say(
            text=f"{plan.skill}: {plan.headline}",  # fallback for notifications
            blocks=build_plan_blocks(plan),
            thread_ts=thread_ts,
        )
    except Exception as e:
        logger.exception(f"app_mention handling failed: {e}")
        say(
            text="Something went wrong drafting that plan. Try again, or add more client detail.",
            thread_ts=event.get("thread_ts") or event.get("ts"),
        )
