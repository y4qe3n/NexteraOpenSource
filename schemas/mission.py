"""Mission resource schema (kind Mission, apiVersion cortex.nextera/v1alpha1).

A mission is the unit of work. An agent claiming it finished is not completion;
completion requires acceptance criteria.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from schemas.common import API_VERSION, ObjectMeta, Permissions, StrictModel


class MissionState(str, Enum):
    DRAFT = "draft"
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MissionBudget(StrictModel):
    amount_zar: float = Field(
        default=0,
        alias="amountZAR",
        ge=0,
        le=0,
        description="v0.1 allows R0 additional spending only.",
    )


class RequiredApproval(StrictModel):
    """Approval request bound to an exact action name.

    Day 5 binds a runtime approval to that action and its exact parameters.
    When ``action`` matches a tool name, policy returns review and the tool
    does not run until a human approves that binding.
    """

    action: str = Field(..., min_length=1)
    reason: str | None = None


class MissionSpec(StrictModel):
    objective: str = Field(..., min_length=1)
    assigned_agents: list[str] = Field(..., alias="assignedAgents", min_length=1)
    inputs: dict[str, Any] = Field(default_factory=dict)
    expected_deliverables: list[str] = Field(
        ...,
        alias="expectedDeliverables",
        min_length=1,
    )
    dependencies: list[str] = Field(default_factory=list)
    deadline: datetime | None = None
    budget: MissionBudget = Field(default_factory=MissionBudget)
    permission_policy: Permissions = Field(
        default_factory=Permissions,
        alias="permissionPolicy",
    )
    required_approvals: list[RequiredApproval] = Field(
        default_factory=list,
        alias="requiredApprovals",
    )
    completion_criteria: list[str] = Field(
        ...,
        alias="completionCriteria",
        min_length=1,
        description="Acceptance criteria. Agent self-report is not completion.",
    )

    @field_validator("assigned_agents", "expected_deliverables", "dependencies", "completion_criteria")
    @classmethod
    def nonempty_strings(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                raise ValueError("list entries must be non-empty strings")
            cleaned.append(text)
        return cleaned

    @field_validator("objective")
    @classmethod
    def objective_not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("objective must be non-empty")
        return text


class MissionStatus(StrictModel):
    state: MissionState = MissionState.DRAFT


class Mission(StrictModel):
    api_version: Literal["cortex.nextera/v1alpha1"] = Field(
        default=API_VERSION,
        alias="apiVersion",
    )
    kind: Literal["Mission"] = "Mission"
    metadata: ObjectMeta
    spec: MissionSpec
    status: MissionStatus = Field(default_factory=MissionStatus)

    @model_validator(mode="after")
    def completed_requires_criteria(self) -> Mission:
        if self.status.state == MissionState.COMPLETED and not self.spec.completion_criteria:
            raise ValueError("completed missions require completionCriteria")
        return self


def parse_mission(data: dict[str, Any]) -> Mission:
    """Validate a mapping as a Mission resource.

    Raises:
        pydantic.ValidationError: if the document is not a valid Mission.
    """
    return Mission.model_validate(data)


def mission_validation_error(data: dict[str, Any]) -> ValidationError | None:
    """Return the validation error for an invalid Mission, or None if valid."""
    try:
        parse_mission(data)
    except ValidationError as exc:
        return exc
    return None


# Canonical Day 1 example mission assigned to ares.
SAMPLE_MISSION: dict[str, Any] = {
    "apiVersion": "cortex.nextera/v1alpha1",
    "kind": "Mission",
    "metadata": {"name": "qualify-inbound-lead"},
    "spec": {
        "objective": "Research and qualify one inbound lead for sales follow-up.",
        "assignedAgents": ["ares"],
        "inputs": {
            "leadName": "Example Corp",
            "source": "inbound-form",
        },
        "expectedDeliverables": [
            "lead-qualification-brief",
        ],
        "dependencies": [],
        "deadline": "2026-12-31T17:00:00Z",
        "budget": {"amountZAR": 0},
        "permissionPolicy": {
            "filesystem": "workspace-only",
            "network": "approved-destinations",
            "messaging": "denied",
            "purchases": "denied",
        },
        "requiredApprovals": [
            {
                "action": "write-qualification-brief",
                "reason": "Supervised autonomy requires human acceptance of the deliverable.",
            }
        ],
        "completionCriteria": [
            "A qualification brief exists in the workspace.",
            "The brief states fit, risks, and a recommended next step.",
            "A human accepts the brief against the completion criteria.",
        ],
    },
    "status": {"state": "draft"},
}
