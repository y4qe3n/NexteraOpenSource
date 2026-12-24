"""In-memory mock mission run and completion check."""

from copy import deepcopy

from cortex.runtime.completion import evaluate_completion
from cortex.runtime.runner import (
    create_agent_from_mapping,
    create_mission_from_mapping,
    run_mission,
)
from cortex.models.mock import MockModel
from schemas.agent import ARES_AGENT, parse_agent
from schemas.mission import SAMPLE_MISSION, MissionState, parse_mission

CHECKABLE_MISSION = {
    "apiVersion": "cortex.nextera/v1alpha1",
    "kind": "Mission",
    "metadata": {"name": "qualify-mock-note"},
    "spec": {
        "objective": "Produce a mock qualification note.",
        "assignedAgents": ["ares"],
        "inputs": {"leadName": "Example Corp"},
        "expectedDeliverables": ["qualification-note"],
        "dependencies": [],
        "budget": {"amountZAR": 0},
        "permissionPolicy": {
            "filesystem": "denied",
            "network": "denied",
            "messaging": "denied",
            "purchases": "denied",
        },
        "requiredApprovals": [],
        "completionCriteria": [
            "qualification-note is present in the mock result",
            "qualification-note contains qualified",
        ],
    },
    "status": {"state": "draft"},
}


def test_sample_mission_stays_verifying_when_model_claims_finished() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(SAMPLE_MISSION)

    record = run_mission("qualify-inbound-lead")

    assert record.last_result is not None
    assert record.last_result.claimed_finished is True
    assert record.mission.status.state == MissionState.VERIFYING
    assert record.completion is not None
    assert record.completion.satisfied is False
    unmet = " ".join(record.completion.unmet).lower()
    assert "human" in unmet
    assert "workspace" in unmet


def test_machine_checkable_mission_can_complete() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(CHECKABLE_MISSION)

    record = run_mission("qualify-mock-note")

    assert record.last_result is not None
    assert record.last_result.claimed_finished is True
    assert record.completion is not None
    assert record.completion.satisfied is True
    assert record.mission.status.state == MissionState.COMPLETED


def test_claimed_finished_alone_does_not_complete() -> None:
    agent = parse_agent(ARES_AGENT)
    mission = parse_mission(SAMPLE_MISSION)
    result = MockModel().complete(mission, agent)

    assert result.claimed_finished is True
    check = evaluate_completion(mission, result)
    assert check.satisfied is False


def test_missing_deliverable_fails_completion_check() -> None:
    mission = parse_mission(CHECKABLE_MISSION)
    agent = parse_agent(ARES_AGENT)
    result = MockModel().complete(mission, agent)
    stripped = result.__class__(
        model=result.model,
        claimed_finished=True,
        summary=result.summary,
        deliverables={},
    )

    check = evaluate_completion(mission, stripped)

    assert check.satisfied is False
    assert any("qualification-note" in item for item in check.unmet)


def test_run_requires_created_agent() -> None:
    data = deepcopy(SAMPLE_MISSION)
    try:
        create_mission_from_mapping(data)
    except Exception as exc:
        assert "ares" in str(exc)
    else:
        raise AssertionError("mission create should require the assigned agent")
