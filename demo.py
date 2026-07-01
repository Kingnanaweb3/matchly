"""Local runner: see Navi work without Slack attached.

Run:  python demo.py

This is the demo-safety net. It proves the spine and the Benefits Finder hero
skill work deterministically, independent of Slack, the network, or any API key.
If this runs, your three-minute demo's core cannot break on camera.
"""

from __future__ import annotations

from agent import Navi
from spine import ClientSnapshot, plan_to_text


def scenario(title: str, request: str, snap: ClientSnapshot, navi: Navi) -> None:
    print("\n" + "#" * 68)
    print(f"# {title}")
    print(f'# caseworker says: "{request}"')
    print("#" * 68)
    plan = navi.run(request, snap)
    print(plan_to_text(plan))


def main() -> None:
    navi = Navi(use_llm=False)  # deterministic for a reproducible demo

    # The hero client: lost her job, single income, one child, wants to
    # eventually run a catering business. One snapshot, seen by every skill.
    catering_client = ClientSnapshot(
        client_ref="case-2041",
        household_size=2,
        monthly_household_income=1800,
        employment_status="unemployed",
        age=34,
        has_children=True,
        residency=True,
        goal_notes="wants to start a catering business",
    )

    scenario(
        "Benefits Finder (hero) - what is she owed right now?",
        "what benefits does this client qualify for?",
        catering_client,
        navi,
    )
    scenario(
        "Job Match - income now",
        "what jobs match her?",
        catering_client,
        navi,
    )
    scenario(
        "Launch - the future she is working toward",
        "what does she need to start the catering business?",
        catering_client,
        navi,
    )

    # A second client to show the matcher actually discriminates.
    senior_client = ClientSnapshot(
        client_ref="case-2042",
        household_size=1,
        monthly_household_income=1500,
        employment_status="unknown",
        age=67,
        has_children=False,
        residency=True,
    )
    scenario(
        "Benefits Finder - a different client, different matches",
        "run a benefits check",
        senior_client,
        navi,
    )


if __name__ == "__main__":
    main()
