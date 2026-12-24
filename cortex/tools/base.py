"""Tool types. Model-generated requests are untrusted input."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Protocol


class ToolCapability(str, Enum):
    """Capability a registered tool needs before it may run."""

    NONE = "none"
    FILESYSTEM = "filesystem"
    NETWORK = "network"
    MESSAGING = "messaging"
    PURCHASES = "purchases"


@dataclass(frozen=True)
class ToolRequest:
    """One model-generated tool request. Not authority to run."""

    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolContext:
    """Invocation context. Tools may write only inside ``workspace``."""

    workspace: Path


@dataclass(frozen=True)
class ToolResult:
    """Outcome of a gateway decision. ``invoked`` is false when denied."""

    name: str
    allowed: bool
    invoked: bool
    reason: str
    output: str | None = None
    review_required: bool = False


class Tool(Protocol):
    """A local tool the registry may invoke after policy allows it."""

    name: str
    capability: ToolCapability
    cost_zar: float

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
        """Run the tool. Must not open a network, shell, or messaging channel."""
