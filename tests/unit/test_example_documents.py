"""Canonical JSON examples must validate against the schemas."""

import json
from pathlib import Path

from schemas.agent import parse_agent
from schemas.mission import parse_mission

EXAMPLES = Path(__file__).resolve().parents[2] / "schemas" / "examples"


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
