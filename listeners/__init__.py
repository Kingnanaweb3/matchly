"""Register all of Navi's listeners on the Bolt app."""

from __future__ import annotations

from slack_bolt import App

from listeners.mentions import handle_app_mention
from listeners.actions import handle_approve, handle_escalate, handle_edit
from listeners.assistant import handle_assistant_thread_started


def register_listeners(app: App) -> None:
    # Invocation
    app.event("app_mention")(handle_app_mention)
    app.event("assistant_thread_started")(handle_assistant_thread_started)

    # Approval gate
    app.action("navi_approve")(handle_approve)
    app.action("navi_escalate")(handle_escalate)
    app.action("navi_edit")(handle_edit)
