"""JSON shapes for the Studio API. Reads the same records the CLI uses."""

from __future__ import annotations

from typing import Any

from cortex.approvals.models import Approval
from cortex.runtime.report import build_completion_report
from cortex.store import MissionRecord
from schemas.agent import Agent
from schemas.mission import MissionState

ACTIVE_STATES = {
    MissionState.DRAFT,
    MissionState.QUEUED,
    MissionState.RUNNING,
    MissionState.AWAITING_APPROVAL,
    MissionState.VERIFYING,
}


def agent_to_dict(agent: Agent) -> dict[str, Any]:
    return agent.model_dump(mode="json", by_alias=True)


def approval_to_dict(approval: Approval) -> dict[str, Any]:
    return {
        "id": approval.id,
        "missionName": approval.mission_name,
        "toolName": approval.tool_name,
        "arguments": dict(approval.arguments),
        "fingerprint": approval.fingerprint,
        "status": approval.status.value,
        "reason": approval.reason,
    }


def mission_summary(record: MissionRecord) -> dict[str, Any]:
    mission = record.mission
    return {
        "name": mission.metadata.name,
        "state": mission.status.state.value,
        "objective": mission.spec.objective,
        "assignedAgents": list(mission.spec.assigned_agents),
        "stepsUsed": record.steps_used,
        "spentZAR": record.spent_zar,
        "pendingApprovalId": record.pending_approval_id,
        "recoveryNote": record.recovery_note,
        "limitNote": record.limit_note,
        "active": mission.status.state in ACTIVE_STATES,
    }


def mission_to_dict(record: MissionRecord) -> dict[str, Any]:
    payload = mission_summary(record)
    payload["document"] = record.mission.model_dump(mode="json", by_alias=True)
    payload["lastResult"] = None
    if record.last_result is not None:
        result = record.last_result
        payload["lastResult"] = {
            "model": result.model,
            "claimedFinished": result.claimed_finished,
            "summary": result.summary,
            "deliverables": dict(result.deliverables),
            "toolRequests": [
                {"name": item.name, "arguments": dict(item.arguments)}
                for item in result.tool_requests
            ],
        }
    payload["completion"] = None
    if record.completion is not None:
        payload["completion"] = {
            "satisfied": record.completion.satisfied,
            "unmet": list(record.completion.unmet),
            "criteria": [
                {"criterion": item.criterion, "passed": item.passed}
                for item in record.completion.criteria
            ],
        }
    payload["toolOutcomes"] = [
        {
            "name": item.name,
            "allowed": item.allowed,
            "invoked": item.invoked,
            "reason": item.reason,
            "output": item.output,
            "reviewRequired": item.review_required,
        }
        for item in record.tool_outcomes
    ]
    payload["pendingRequests"] = [
        {"name": item.name, "arguments": dict(item.arguments)}
        for item in record.pending_requests
    ]
    report = build_completion_report(record)
    payload["report"] = None if report is None else report.to_dict()
    return payload
