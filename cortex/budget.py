"""R0 budget enforcement. This week any spend is denied."""

from __future__ import annotations

from typing import Any

from cortex.tools.base import Tool, ToolRequest
from schemas.agent import Agent
from schemas.mission import Mission

_COST_KEYS = ("costZAR", "amountZAR", "cost_zar", "amount_zar")


def tool_cost_zar(tool: Tool | None) -> float:
    if tool is None:
        return 0.0
    raw = getattr(tool, "cost_zar", 0) or 0
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 0.0


def request_cost_zar(request: ToolRequest) -> float:
    arguments = request.arguments if isinstance(request.arguments, dict) else {}
    highest = 0.0
    for key in _COST_KEYS:
        if key not in arguments:
            continue
        highest = max(highest, _as_cost(arguments.get(key)))
    return highest


def action_cost_zar(tool: Tool | None, request: ToolRequest) -> float:
    return max(tool_cost_zar(tool), request_cost_zar(request))


def remaining_budget_zar(agent: Agent, mission: Mission, spent_zar: float = 0.0) -> float:
    cap = min(float(agent.spec.limits.budget_zar), float(mission.spec.budget.amount_zar))
    return cap - float(spent_zar)


def spend_denied_reason(
    agent: Agent,
    mission: Mission,
    tool: Tool | None,
    request: ToolRequest,
    spent_zar: float = 0.0,
) -> str | None:
    """Return a deny reason when the action would spend money under the R0 cap."""
    cost = action_cost_zar(tool, request)
    if cost <= 0:
        return None
    remaining = remaining_budget_zar(agent, mission, spent_zar)
    if remaining <= 0 or cost > remaining:
        return (
            f"R0 budget denies spend of {cost:g} ZAR "
            f"(remaining {max(remaining, 0):g} ZAR)"
        )
    return None


def _as_cost(value: Any) -> float:
    if value is None or isinstance(value, bool):
        return 0.0
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return 0.0
    return amount if amount > 0 else 0.0
