"""Listener: assistant side-panel suggested prompts.

Gives the caseworker one-tap starting points in the Assistant panel.
"""

from __future__ import annotations

from logging import Logger

from slack_bolt.context.set_suggested_prompts import SetSuggestedPrompts

SUGGESTED_PROMPTS = [
    {"title": "Benefits check", "message": "What benefits does this client qualify for?"},
    {"title": "Job match", "message": "What jobs match this client's experience?"},
    {"title": "Start a business", "message": "What does this client need to start a business?"},
]


def handle_assistant_thread_started(set_suggested_prompts: SetSuggestedPrompts, logger: Logger) -> None:
    try:
        set_suggested_prompts(
            prompts=SUGGESTED_PROMPTS,
            title="Describe a client and I'll draft a plan for your review.",
        )
    except Exception as e:
        logger.exception(f"assistant thread started failed: {e}")
