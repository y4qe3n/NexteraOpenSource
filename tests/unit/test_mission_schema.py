"""Schema validation for Mission resources."""

from copy import deepcopy

import pytest
from pydantic import ValidationError

from schemas.common import FilesystemPermission, PurchasesPermission
from schemas.mission import SAMPLE_MISSION, MissionState, parse_mission


def test_valid_mission_is_accepted() -> None:
    mission = parse_mission(SAMPLE_MISSION)

    assert mission.api_version == "cortex.nextera/v1alpha1"
    assert mission.kind == "Mission"
    assert mission.metadata.name == "qualify-inbound-lead"
    assert mission.spec.objective.startswith("Research and qualify")
    assert mission.spec.assigned_agents == ["ares"]
    assert mission.spec.expected_deliverables == ["lead-qualification-brief"]
    assert mission.spec.budget.amount_zar == 0
    assert mission.spec.permission_policy.filesystem == FilesystemPermission.WORKSPACE_ONLY
    assert mission.spec.permission_policy.purchases == PurchasesPermission.DENIED
    assert mission.spec.permission_policy.allowed_tools == []
    assert mission.spec.completion_criteria
    assert mission.status.state == MissionState.DRAFT


@pytest.mark.parametrize(
    "state",
    [
        "draft",
        "queued",
        "running",
        "awaiting_approval",
        "verifying",
        "completed",
        "failed",
        "cancelled",
    ],
)
def test_mission_states_are_accepted(state: str) -> None:
    data = deepcopy(SAMPLE_MISSION)
    data["status"] = {"state": state}

    mission = parse_mission(data)

    assert mission.status.state.value == state


def test_omitted_permission_policy_denies_by_default() -> None:
    data = deepcopy(SAMPLE_MISSION)
    del data["spec"]["permissionPolicy"]

    mission = parse_mission(data)

    assert mission.spec.permission_policy.filesystem.value == "denied"
    assert mission.spec.permission_policy.network.value == "denied"
    assert mission.spec.permission_policy.messaging.value == "denied"
    assert mission.spec.permission_policy.purchases.value == "denied"
    assert mission.spec.permission_policy.allowed_tools == []


def test_invalid_mission_missing_objective_is_rejected() -> None:
    data = deepcopy(SAMPLE_MISSION)
    del data["spec"]["objective"]

    with pytest.raises(ValidationError):
        parse_mission(data)


def test_invalid_mission_without_completion_criteria_is_rejected() -> None:
    data = deepcopy(SAMPLE_MISSION)
    data["spec"]["completionCriteria"] = []

    with pytest.raises(ValidationError):
        parse_mission(data)


def test_invalid_mission_unknown_state_is_rejected() -> None:
    data = deepcopy(SAMPLE_MISSION)
    data["status"] = {"state": "done"}

    with pytest.raises(ValidationError):
        parse_mission(data)


def test_invalid_mission_positive_budget_is_rejected() -> None:
    data = deepcopy(SAMPLE_MISSION)
    data["spec"]["budget"]["amountZAR"] = 50

    with pytest.raises(ValidationError):
        parse_mission(data)


def test_invalid_mission_extra_field_is_rejected() -> None:
    data = deepcopy(SAMPLE_MISSION)
    data["spec"]["agentClaimedFinished"] = True

    with pytest.raises(ValidationError):
        parse_mission(data)
