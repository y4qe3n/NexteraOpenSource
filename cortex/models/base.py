"""Model adapter types. This week ships a mock adapter only."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from cortex.tools.base import ToolRequest
from schemas.agent import Agent
from schemas.mission import Mission


@dataclass(frozen=True)
class ModelResult:
    """Structured output from one model call.

    ``claimed_finished`` is the model's self-report. It is not completion.
    ``tool_requests`` are untrusted; the gateway checks policy before any
    tool runs.
    """

    model: str
    claimed_finished: bool
    summary: str
    deliverables: dict[str, str] = field(default_factory=dict)
    tool_requests: tuple[ToolRequest, ...] = ()


class ModelAdapter(Protocol):
    """Produces deterministic or provider output for a mission step."""

    name: str

    def complete(self, mission: Mission, agent: Agent) -> ModelResult:
        """Run one bounded model step. Must not spend money."""
