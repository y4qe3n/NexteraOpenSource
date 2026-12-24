"""Tool gateway. Policy is checked before any tool is invoked."""

from __future__ import annotations

import os
from pathlib import Path

from cortex.budget import spend_denied_reason
from cortex.policies.engine import PolicyEffect, PolicyEngine
from cortex.tools.base import ToolContext, ToolRequest, ToolResult
from cortex.tools.registry import ToolRegistry, default_registry
from schemas.agent import Agent
from schemas.mission import Mission

DEFAULT_WORKSPACE_RELATIVE = Path(".cortex") / "workspace"


def default_workspace() -> Path:
    """Return the workspace directory.

    ``CORTEX_WORKSPACE`` wins when set. Otherwise files live under
    ``.cortex/workspace`` in the current working directory.
    """
    override = os.environ.get("CORTEX_WORKSPACE")
    if override:
        return Path(override)
    return Path.cwd() / DEFAULT_WORKSPACE_RELATIVE


class ToolGateway:
    """Invoke a registered tool only after the policy engine allows it."""

    def __init__(
        self,
        registry: ToolRegistry | None = None,
        policy: PolicyEngine | None = None,
        workspace: Path | None = None,
    ) -> None:
        self.registry = registry or default_registry()
        self.policy = policy or PolicyEngine(self.registry)
        self.workspace = Path(workspace) if workspace is not None else default_workspace()

    def handle(
        self,
        request: ToolRequest,
        agent: Agent,
        mission: Mission,
        *,
        spent_zar: float = 0.0,
        approved_fingerprint: str | None = None,
    ) -> ToolResult:
        decision = self.policy.evaluate(request.name, agent, mission)
        if decision.effect == PolicyEffect.DENY or (
            not decision.allowed and decision.effect != PolicyEffect.REVIEW
        ):
            return ToolResult(
                name=request.name,
                allowed=False,
                invoked=False,
                reason=decision.reason,
            )

        tool = self.registry.get(decision.tool_name or request.name)
        if tool is None:
            return ToolResult(
                name=request.name,
                allowed=False,
                invoked=False,
                reason=f"tool is not registered: {request.name}",
            )

        spend_reason = spend_denied_reason(agent, mission, tool, request, spent_zar)
        if spend_reason is not None:
            return ToolResult(
                name=request.name,
                allowed=False,
                invoked=False,
                reason=spend_reason,
            )

        if decision.effect == PolicyEffect.REVIEW and approved_fingerprint is None:
            return ToolResult(
                name=request.name,
                allowed=False,
                invoked=False,
                reason=decision.reason,
                review_required=True,
            )

        if approved_fingerprint is not None:
            from cortex.approvals.binding import arguments_match

            if not arguments_match(request.name, request.arguments, approved_fingerprint):
                return ToolResult(
                    name=request.name,
                    allowed=False,
                    invoked=False,
                    reason="approval does not match the current tool parameters",
                )

        self.workspace.mkdir(parents=True, exist_ok=True)
        context = ToolContext(workspace=self.workspace)
        try:
            output = tool.invoke(dict(request.arguments), context)
        except Exception as exc:
            return ToolResult(
                name=request.name,
                allowed=True,
                invoked=True,
                reason=f"tool failed: {exc}",
                output=None,
            )
        return ToolResult(
            name=request.name,
            allowed=True,
            invoked=True,
            reason="allowed",
            output=output,
        )
