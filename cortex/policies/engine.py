"""Deny-by-default tool policy.

A tool runs only when it is registered, both the agent permissions and the
mission policy list that exact name, and both grant the capability the tool
requires. Anything else is denied.
"""

from __future__ import annotations

from dataclasses import dataclass

from cortex.tools.base import Tool, ToolCapability
from cortex.tools.registry import ToolRegistry
from schemas.agent import Agent
from schemas.common import (
    FilesystemPermission,
    MessagingPermission,
    NetworkPermission,
    Permissions,
    PurchasesPermission,
)
from schemas.mission import Mission


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    tool_name: str


class PolicyEngine:
    """Evaluate one tool request against agent and mission policy."""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    def evaluate(self, tool_name: str, agent: Agent, mission: Mission) -> PolicyDecision:
        name = (tool_name or "").strip()
        if not name:
            return PolicyDecision(False, "tool name is empty", tool_name)

        tool = self._registry.get(name)
        if tool is None:
            return PolicyDecision(False, f"tool is not registered: {name}", name)

        agent_decision = _check_side("agent", agent.spec.permissions, tool)
        if agent_decision is not None:
            return PolicyDecision(False, agent_decision, name)

        mission_decision = _check_side("mission", mission.spec.permission_policy, tool)
        if mission_decision is not None:
            return PolicyDecision(False, mission_decision, name)

        return PolicyDecision(True, "allowed", name)


def _check_side(side: str, permissions: Permissions, tool: Tool) -> str | None:
    if tool.name not in permissions.allowed_tools:
        return f"tool is not on the {side} allow list: {tool.name}"
    return _capability_denied(side, permissions, tool.capability)


def _capability_denied(
    side: str,
    permissions: Permissions,
    capability: ToolCapability,
) -> str | None:
    if capability == ToolCapability.NONE:
        return None
    if capability == ToolCapability.FILESYSTEM:
        if permissions.filesystem != FilesystemPermission.WORKSPACE_ONLY:
            return f"{side} filesystem permission does not allow this tool"
        return None
    if capability == ToolCapability.NETWORK:
        if permissions.network != NetworkPermission.APPROVED_DESTINATIONS:
            return f"{side} network permission does not allow this tool"
        return None
    if capability == ToolCapability.MESSAGING:
        if permissions.messaging != MessagingPermission.APPROVED_CHANNELS:
            return f"{side} messaging permission does not allow this tool"
        return None
    if capability == ToolCapability.PURCHASES:
        if permissions.purchases != PurchasesPermission.DENIED:
            return None
        return f"{side} purchases permission does not allow this tool"
    return f"{side} policy does not allow capability {capability.value}"
