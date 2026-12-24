"""Audit event records. Model private reasoning is never stored."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AuditEventType(str, Enum):
    TOOL_REQUEST = "tool_request"
    POLICY_DECISION = "policy_decision"
    APPROVAL = "approval"
    DENIAL = "denial"
    EXECUTION_RESULT = "execution_result"


# Fields that would leak hidden model scratch work if a caller tried to log them.
FORBIDDEN_DETAIL_KEYS = frozenset(
    {
        "reasoning",
        "private_reasoning",
        "chain_of_thought",
        "chainOfThought",
        "thoughts",
        "scratchpad",
        "hidden",
        "internal_monologue",
        "internalMonologue",
    }
)


@dataclass(frozen=True)
class AuditEvent:
    """One operator-visible audit record.

    Required identity fields: agent, mission, tool, decision, reason,
    policy version. ``details`` may hold arguments or outcomes, never
    model private reasoning.
    """

    id: str
    timestamp: str
    event_type: AuditEventType
    agent: str
    mission: str
    tool: str
    decision: str
    reason: str
    policy_version: str
    details: dict[str, Any] = field(default_factory=dict)
