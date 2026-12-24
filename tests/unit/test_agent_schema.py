"""Schema validation for Agent resources."""

from copy import deepcopy

import pytest
from pydantic import ValidationError

from schemas.agent import ARES_AGENT, parse_agent
from schemas.common import (
    FilesystemPermission,
    MessagingPermission,
    NetworkPermission,
    PurchasesPermission,
)


def test_valid_ares_agent_is_accepted() -> None:
    agent = parse_agent(ARES_AGENT)

    assert agent.api_version == "cortex.nextera/v1alpha1"
    assert agent.kind == "Agent"
    assert agent.metadata.name == "ares"
    assert agent.spec.role == "Business development specialist"
    assert agent.spec.department == "sales"
    assert agent.spec.autonomy.value == "supervised"
    assert agent.spec.skills == [
        "business-research",
        "lead-qualification",
        "mission-reporting",
    ]
    assert agent.spec.limits.max_steps == 30
    assert agent.spec.limits.max_runtime_seconds == 900
    assert agent.spec.limits.budget_zar == 0
    assert agent.spec.permissions.filesystem == FilesystemPermission.WORKSPACE_ONLY
    assert agent.spec.permissions.network == NetworkPermission.APPROVED_DESTINATIONS
    assert agent.spec.permissions.messaging == MessagingPermission.DENIED
    assert agent.spec.permissions.purchases == PurchasesPermission.DENIED
    assert agent.spec.permissions.allowed_tools == []
    assert agent.spec.memory.enabled is True
    assert agent.spec.memory.scope.value == "sales"


def test_omitted_permissions_deny_by_default() -> None:
    data = deepcopy(ARES_AGENT)
    del data["spec"]["permissions"]

    agent = parse_agent(data)

    assert agent.spec.permissions.filesystem == FilesystemPermission.DENIED
    assert agent.spec.permissions.network == NetworkPermission.DENIED
    assert agent.spec.permissions.messaging == MessagingPermission.DENIED
    assert agent.spec.permissions.purchases == PurchasesPermission.DENIED
    assert agent.spec.permissions.allowed_tools == []


def test_invalid_agent_missing_name_is_rejected() -> None:
    data = deepcopy(ARES_AGENT)
    del data["metadata"]["name"]

    with pytest.raises(ValidationError):
        parse_agent(data)


def test_invalid_agent_wrong_kind_is_rejected() -> None:
    data = deepcopy(ARES_AGENT)
    data["kind"] = "Mission"

    with pytest.raises(ValidationError):
        parse_agent(data)


def test_invalid_agent_unknown_permission_is_rejected() -> None:
    data = deepcopy(ARES_AGENT)
    data["spec"]["permissions"]["filesystem"] = "unrestricted"

    with pytest.raises(ValidationError):
        parse_agent(data)


def test_invalid_agent_positive_budget_is_rejected() -> None:
    data = deepcopy(ARES_AGENT)
    data["spec"]["limits"]["budgetZAR"] = 1

    with pytest.raises(ValidationError):
        parse_agent(data)


def test_invalid_agent_extra_field_is_rejected() -> None:
    data = deepcopy(ARES_AGENT)
    data["spec"]["unrestrictedShell"] = True

    with pytest.raises(ValidationError):
        parse_agent(data)
