"""Deterministic mock model. No network and no paid APIs."""

from __future__ import annotations

from cortex.models.base import ModelResult
from schemas.agent import Agent
from schemas.mission import Mission

MOCK_MODEL_NAME = "mock"


class MockModel:
    """Local adapter that returns the same structured output for the same mission."""

    name = MOCK_MODEL_NAME

    def complete(self, mission: Mission, agent: Agent) -> ModelResult:
        deliverables = {
            deliverable: _deliverable_text(mission, agent, deliverable)
            for deliverable in mission.spec.expected_deliverables
        }
        summary = (
            f"Mock run of {mission.metadata.name} by {agent.metadata.name}: "
            f"produced {', '.join(mission.spec.expected_deliverables)}."
        )
        return ModelResult(
            model=self.name,
            claimed_finished=True,
            summary=summary,
            deliverables=deliverables,
        )


def _deliverable_text(mission: Mission, agent: Agent, deliverable: str) -> str:
    lead = mission.spec.inputs.get("leadName", "the assigned subject")
    return (
        f"{deliverable} for mission {mission.metadata.name}.\n"
        f"Agent: {agent.metadata.name}.\n"
        f"Objective: {mission.spec.objective}\n"
        f"Subject: {lead}.\n"
        "Fit: the subject matches the stated objective.\n"
        "Risks: source data is incomplete.\n"
        "Recommended next step: review the brief against the completion criteria.\n"
        "Status: qualified.\n"
    )
