"""Deny-by-default tool policy.

A tool runs only when it is registered, both the agent permissions and the
mission policy list that exact name, and both grant the capability the tool
requires. When those checks pass and the mission lists the tool in
``requiredApprovals``, the decision is review: the tool must not run until a
human approves that exact action. Anything else is denied.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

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

POLICY_VERSION = "cortex.policy/v1"


class PolicyEffect(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REVIEW = "review"


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    tool_name: str
    effect: PolicyEffect = PolicyEffect.DENY

    def __post_init__(self) -> None:
        if self.allowed and self.effect == PolicyEffect.DENY:
            object.__setattr__(self, "effect", PolicyEffect.ALLOW)


class PolicyEngine:
    """Evaluate one tool request against agent and mission policy."""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    def evaluate(self, tool_name: str, agent: Agent, mission: Mission) -> PolicyDecision:
        name = (tool_name or "").strip()
        if not name:
            return PolicyDecision(False, "tool name is empty", tool_name, PolicyEffect.DENY)

        tool = self._registry.get(name)
        if tool is None:
            return PolicyDecision(
                False,
                f"tool is not registered: {name}",
                name,
                PolicyEffect.DENY,
            )

        agent_decision = _check_side("agent", agent.spec.permissions, tool)
        if agent_decision is not None:
            return PolicyDecision(False, agent_decision, name, PolicyEffect.DENY)

        mission_decision = _check_side("mission", mission.spec.permission_policy, tool)
        if mission_decision is not None:
            return PolicyDecision(False, mission_decision, name, PolicyEffect.DENY)

        review_reason = _review_reason(name, mission)
        if review_reason is not None:
            return PolicyDecision(False, review_reason, name, PolicyEffect.REVIEW)

        return PolicyDecision(True, "allowed", name, PolicyEffect.ALLOW)


def _review_reason(tool_name: str, mission: Mission) -> str | None:
    for item in mission.spec.required_approvals:
        if item.action.strip() == tool_name:
            if item.reason:
                return f"review required: {item.reason}"
            return f"review required for {tool_name}"
    return None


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
