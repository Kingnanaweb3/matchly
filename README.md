# Matchly — @Navi

A Slack agent for the economic-opportunity / Slack Agent for Good track.

One agent a caseworker, job coach, or advisor `@mentions`. It bridges a client
to what they are **owed**, what they can **earn**, and what they can **build** —
three skills sharing one trust spine, with a caseworker approval gate so nothing
reaches a client until a human signs off.

- **Product:** Matchly
- **Agent:** @Navi
- **Skills:** Benefits Finder (hero), Job Match, Launch
- **Lead technology:** Real-Time Search (live-rules freshness engine)
- **Track:** Slack Agent for Good — economic opportunity

## Why one agent, not three bots

All three skills take a messy human situation, check rules that change and are
buried, and return a current, structured plan — for the **same** client, in the
**same** thread. The caseworker describes the person once (the client snapshot)
and any skill runs on it. That shared spine is what makes this one product.

## Architecture

```
Slack surface (Agent Kit: chat, streaming, Block Kit cards)
        │  caseworker @mentions Navi
        ▼
@Navi agent  ──►  picks a skill, drafts a plan
        │
        ├── Benefits Finder   (hero, implemented)
        ├── Job Match         (on the spine, data source pending)
        └── Launch            (on the spine, data source pending)
        │
        ▼
Shared trust spine
        ├── Client snapshot     (described once, reused)
        ├── Live-rules engine   (Real-Time Search + seeded corpus)
        └── Action-plan card    (one format, ends at the approval gate)
        │
        ▼
Caseworker approval gate  ──►  only approved plans reach the client
```

## What is real vs. pending (honest status)

- **Real, working today:** the spine (client snapshot, freshness engine with a
  seeded demo-safe corpus, shared card format), the Benefits Finder hero skill
  with a transparent explainable eligibility matcher, deterministic routing, the
  Slack listeners, and the approval-gate buttons.
- **Optional when keyed:** Claude-powered request routing and free-text snapshot
  parsing (set `ANTHROPIC_API_KEY`). Everything runs without it.
- **Pending wiring:** Job Match and Launch share the spine and card format but
  return scaffold plans until their data sources (a partner job board via MCP,
  live postings and licensing rules via Real-Time Search) are connected. The
  freshness engine's `build_rts_refresher` is the single hook for that.

The seeded corpus in `spine/rules/benefits_seed.json` is **illustrative**, not
real programs or thresholds. A deploying org replaces it with current, verified
rules; the freshness engine re-verifies entries via Real-Time Search before a
plan is drafted.

## Run the local demo (no Slack, no key, never breaks)

```sh
python3 demo.py
```

This proves the spine and hero skill end to end and is your demo-safety net.

## Run against your Slack sandbox

1. `python3 -m venv .venv && source .venv/bin/activate`
2. `pip install -r requirements.txt`
3. Create the app from `manifest.json` (or `slack create agent` then port these
   files into the template's `agent/tools` and `listeners`).
4. `cp .env.sample .env` and fill in `SLACK_BOT_TOKEN` and `SLACK_APP_TOKEN`
   (Socket Mode needs an app-level token with `connections:write`).
5. `python3 app.py`
6. Invite Navi to a channel: `/invite @Navi`, then mention it:
   `@Navi single mother, household of 2, unemployed, $1800/mo, has one child`

To enable the Slack MCP Server and Real-Time Search, switch the manifest to HTTP
mode with OAuth (see Slack's "adding agent features" guide) and set
`SLACK_RTS_ENABLED=true` to turn on the freshness refresh.

## Three-minute demo flow

1. Introduce one client: lost her job, single income, one child, wants to start
   a catering business.
2. `@Navi` benefits check → approve the plan → it clears to share.
3. Same client, ask Job Match, then Launch — one snapshot, three doors.
4. Close on the freshness note: the rules change constantly; being current is
   the difference between a client getting what they're owed and missing it.

## Git safety

Your working repo is rooted at your home directory. Initialise git **inside this
project folder**, and never run `git add .` or `git add -A` from a parent
directory — stage explicit paths. A `.gitignore` is included; keep `.env` out of
version control.

## Layout

```
matchly/
  app.py                     Bolt entry point (Socket Mode)
  manifest.json              Slack app manifest
  demo.py                    local runner (no Slack needed)
  agent/
    navi.py                  the brain: routes a request to a skill
    tools.py                 the @tool registry + the three skills
  spine/
    snapshot.py              client described once, reused
    freshness.py             live-rules engine + RTS hook
    cards.py                 shared action-plan card + approval gate
    rules/benefits_seed.json seeded, demo-safe corpus
  listeners/
    mentions.py              @Navi handler
    snapshot_parse.py        free text -> client snapshot
    actions.py               approval-gate buttons
    assistant.py             side-panel suggested prompts
```
