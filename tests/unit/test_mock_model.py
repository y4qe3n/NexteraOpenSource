"""Mock model adapter: deterministic, local, no paid providers."""

from copy import deepcopy
from pathlib import Path

from cortex.models.mock import MockModel
from schemas.agent import ARES_AGENT, parse_agent
from schemas.mission import SAMPLE_MISSION, parse_mission

MOCK_SOURCE = Path(__file__).resolve().parents[2] / "cortex" / "models" / "mock.py"


def test_mock_model_is_deterministic() -> None:
    agent = parse_agent(ARES_AGENT)
    mission = parse_mission(SAMPLE_MISSION)
    model = MockModel()

    first = model.complete(mission, agent)
    second = model.complete(mission, agent)

    assert first == second
    assert first.model == "mock"
    assert first.claimed_finished is True
    assert "lead-qualification-brief" in first.deliverables
    brief = first.deliverables["lead-qualification-brief"]
    assert "Fit:" in brief
    assert "Risks:" in brief
    assert "Recommended next step:" in brief


def test_mock_model_output_changes_with_mission_name() -> None:
    agent = parse_agent(ARES_AGENT)
    data = deepcopy(SAMPLE_MISSION)
    data["metadata"]["name"] = "qualify-other-lead"
    other = parse_mission(data)

    baseline = MockModel().complete(parse_mission(SAMPLE_MISSION), agent)
    changed = MockModel().complete(other, agent)

    assert baseline.deliverables != changed.deliverables


def test_mock_adapter_source_has_no_network_or_provider_sdk() -> None:
    source = MOCK_SOURCE.read_text(encoding="utf-8")
    forbidden = (
        "import requests",
        "from requests",
        "httpx",
        "urllib",
        "openai",
        "anthropic",
        "socket",
        "aiohttp",
    )
    for name in forbidden:
        assert name not in source
