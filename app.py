"""Matchly / @Navi - Bolt for Python entry point.

Socket Mode is used so you can run locally against your Slack sandbox without
ngrok or a public URL. (The Slack MCP Server and OAuth path require HTTP mode;
see the README for that upgrade once the hero skill is solid.)

Run:
    python app.py
"""

from __future__ import annotations

import logging
import os

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from listeners import register_listeners

logging.basicConfig(level=logging.INFO)

app = App(token=os.environ["SLACK_BOT_TOKEN"])
register_listeners(app)


if __name__ == "__main__":
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    handler.start()
