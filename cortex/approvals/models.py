"""Approval records bound to one tool invocation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    MISMATCHED = "mismatched"


@dataclass(frozen=True)
class Approval:
    """One human decision bound to an exact tool and parameter set."""

    id: str
    mission_name: str
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    fingerprint: str = ""
    status: ApprovalStatus = ApprovalStatus.PENDING
    reason: str | None = None
