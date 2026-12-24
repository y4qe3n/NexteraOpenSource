"""Canonical JSON examples must validate against the schemas."""

import json
from pathlib import Path

from schemas.agent import parse_agent
from schemas.mission import parse_mission

EXAMPLES = Path(__file__).resolve().parents[2] / "schemas" / "examples"

AGENT_EXAMPLES = (
    "ares.agent.json",
    "ares-tools.agent.json",
    "ares-echo.agent.json",
    "ares-one-step.agent.json",
)
MISSION_EXAMPLES = (
    "qualify-inbound-lead.mission.json",
    "qualify-mock-note.mission.json",
    "echo-note.mission.json",
    "denied-write.mission.json",
    "review-write.mission.json",
    "budget-write.mission.json",
    "step-limit.mission.json",
    "audit-echo.mission.json",
)


def test_ares_example_json_is_valid() -> None:
    data = json.loads((EXAMPLES / "ares.agent.json").read_text(encoding="utf-8"))
    agent = parse_agent(data)
    assert agent.metadata.name == "ares"


def test_sample_mission_example_json_is_valid() -> None:
    data = json.loads(
        (EXAMPLES / "qualify-inbound-lead.mission.json").read_text(encoding="utf-8")
    )
    mission = parse_mission(data)
    assert mission.metadata.name == "qualify-inbound-lead"
    assert mission.spec.completion_criteria


def test_checklist_example_documents_are_valid() -> None:
    for name in AGENT_EXAMPLES:
        data = json.loads((EXAMPLES / name).read_text(encoding="utf-8"))
        agent = parse_agent(data)
        assert agent.metadata.name == "ares"
        assert agent.spec.model == "mock"
        assert agent.spec.limits.budget_zar == 0

    for name in MISSION_EXAMPLES:
        data = json.loads((EXAMPLES / name).read_text(encoding="utf-8"))
        mission = parse_mission(data)
        assert mission.spec.assigned_agents == ["ares"]
        assert mission.spec.budget.amount_zar == 0
        assert mission.spec.completion_criteria
