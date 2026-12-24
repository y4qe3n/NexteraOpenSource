"""Agent resource schema (kind Agent, apiVersion cortex.nextera/v1alpha1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, ValidationError, field_validator, model_validator

from schemas.common import (
    API_VERSION,
    Autonomy,
    MemorySpec,
    ObjectMeta,
    Permissions,
    ResourceLimits,
    StrictModel,
)


class AgentSpec(StrictModel):
    role: str = Field(..., min_length=1)
    department: str = Field(..., min_length=1)
    model: str = Field(
        ...,
        min_length=1,
        description="Model identifier. This week only local/mock names are used.",
    )
    autonomy: Autonomy
    skills: list[str] = Field(default_factory=list)
    limits: ResourceLimits
    permissions: Permissions = Field(default_factory=Permissions)
    memory: MemorySpec = Field(default_factory=MemorySpec)

    @field_validator("skills")
    @classmethod
    def skills_are_nonempty_names(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for skill in value:
            name = skill.strip()
            if not name:
                raise ValueError("skill names must be non-empty")
            cleaned.append(name)
        return cleaned

    @model_validator(mode="after")
    def memory_scope_matches_enabled(self) -> AgentSpec:
        if self.memory.enabled and self.memory.scope.value == "none":
            raise ValueError("memory.scope must be set when memory.enabled is true")
        if not self.memory.enabled and self.memory.scope.value != "none":
            raise ValueError("memory.scope must be none when memory.enabled is false")
        return self


class Agent(StrictModel):
    api_version: Literal["cortex.nextera/v1alpha1"] = Field(
        default=API_VERSION,
        alias="apiVersion",
    )
    kind: Literal["Agent"] = "Agent"
    metadata: ObjectMeta
    spec: AgentSpec


def parse_agent(data: dict[str, Any]) -> Agent:
    """Validate a mapping as an Agent resource.

    Raises:
        pydantic.ValidationError: if the document is not a valid Agent.
    """
    return Agent.model_validate(data)


def agent_validation_error(data: dict[str, Any]) -> ValidationError | None:
    """Return the validation error for an invalid Agent, or None if valid."""
    try:
        parse_agent(data)
    except ValidationError as exc:
        return exc
    return None


# Canonical Day 1 example: ares, supervised sales agent, R0 budget.
ARES_AGENT: dict[str, Any] = {
    "apiVersion": "cortex.nextera/v1alpha1",
    "kind": "Agent",
    "metadata": {"name": "ares"},
    "spec": {
        "role": "Business development specialist",
        "department": "sales",
        "model": "mock",
        "autonomy": "supervised",
        "skills": [
            "business-research",
            "lead-qualification",
            "mission-reporting",
        ],
        "limits": {
            "maxSteps": 30,
            "maxRuntimeSeconds": 900,
            "budgetZAR": 0,
        },
        "permissions": {
            "filesystem": "workspace-only",
            "network": "approved-destinations",
            "messaging": "denied",
            "purchases": "denied",
        },
        "memory": {
            "enabled": True,
            "scope": "sales",
        },
    },
}
