"""Listeners for the approval gate buttons.

This is the human-in-the-loop boundary. Navi only ever drafts; one of these
fires when the caseworker decides. Approve marks the plan as cleared to share
with the client; Escalate routes it to a supervisor; Edit invites changes.
"""

from __future__ import annotations

from logging import Logger

from slack_bolt import Ack, BoltContext
from slack_sdk import WebClient


def handle_approve(ack: Ack, body: dict, client: WebClient, context: BoltContext, logger: Logger) -> None:
    ack()
    skill = (body.get("actions") or [{}])[0].get("value", "plan")
    user = context.user_id
    channel = context.channel_id
    ts = body.get("message", {}).get("ts")
    try:
        client.chat_postMessage(
            channel=channel,
            thread_ts=ts,
            text=f":white_check_mark: <@{user}> approved this {skill} plan. Cleared to share with the client.",
        )
    except Exception as e:
        logger.exception(f"approve handler failed: {e}")


def handle_escalate(ack: Ack, body: dict, client: WebClient, context: BoltContext, logger: Logger) -> None:
    ack()
    skill = (body.get("actions") or [{}])[0].get("value", "plan")
    user = context.user_id
    channel = context.channel_id
    ts = body.get("message", {}).get("ts")
    try:
        client.chat_postMessage(
            channel=channel,
            thread_ts=ts,
            text=f":rotating_light: <@{user}> escalated this {skill} plan for supervisor review.",
        )
    except Exception as e:
        logger.exception(f"escalate handler failed: {e}")


def handle_edit(ack: Ack, body: dict, client: WebClient, context: BoltContext, logger: Logger) -> None:
    ack()
    user = context.user_id
    channel = context.channel_id
    ts = body.get("message", {}).get("ts")
    try:
        client.chat_postMessage(
            channel=channel,
            thread_ts=ts,
            text=(
                f"<@{user}> wants to refine this plan. Reply in-thread with the "
                "correction (e.g. updated income or household size) and I'll redraft."
            ),
        )
    except Exception as e:
        logger.exception(f"edit handler failed: {e}")
