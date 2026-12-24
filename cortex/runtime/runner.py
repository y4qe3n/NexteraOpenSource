"""Run one mission against the mock model and persist the result."""

from __future__ import annotations

from typing import Any

from cortex.approvals.models import ApprovalStatus
from cortex.approvals.service import (
    ApprovalError,
    binding_matches_request,
    cancel_pending_for_mission,
    create_pending_approval,
    get_approval,
    mark_approval,
)
from cortex.audit.log import record_event
from cortex.audit.models import AuditEventType
from cortex.budget import action_cost_zar
from cortex.models.mock import MOCK_MODEL_NAME, MockModel
from cortex.runtime.completion import evaluate_completion
from cortex.store import MissionRecord, Store, get_store
from cortex.tools.base import ToolRequest, ToolResult
from cortex.tools.gateway import ToolGateway
from schemas.agent import Agent
from schemas.mission import Mission, MissionState, MissionStatus

STEP_LIMIT_NOTE = "step limit reached; remaining actions were not run"
CANCEL_NOTE = "mission cancelled; remaining actions were not run"
REJECT_NOTE = "approval rejected; action was not executed"
MISMATCH_NOTE = "approval parameters changed; action was not executed"

_CANCELLABLE = {
    MissionState.DRAFT,
    MissionState.QUEUED,
    MissionState.RUNNING,
    MissionState.AWAITING_APPROVAL,
}


class MissionRunError(ValueError):
    """Raised when a mission cannot be created or run."""


def create_agent_from_mapping(data: dict, store: Store | None = None):
    from schemas.agent import parse_agent

    store = store or get_store()
    agent = parse_agent(data)
    name = agent.metadata.name
    if store.get_agent(name) is not None:
        raise MissionRunError(f"agent already exists: {name}")
    store.put_agent(agent)
    return agent


def create_mission_from_mapping(data: dict, store: Store | None = None):
    from schemas.mission import parse_mission

    store = store or get_store()
    mission = parse_mission(data)
    name = mission.metadata.name
    if store.get_mission(name) is not None:
        raise MissionRunError(f"mission already exists: {name}")
    for agent_name in mission.spec.assigned_agents:
        if store.get_agent(agent_name) is None:
            raise MissionRunError(f"assigned agent is not created: {agent_name}")
    record = MissionRecord(mission=mission)
    store.put_mission(record)
    return record


def run_mission(name: str, store: Store | None = None) -> MissionRecord:
    """Execute the mock model once, then apply the completion check."""
    store = store or get_store()
    record = store.get_mission(name)
    if record is None:
        raise MissionRunError(f"mission not found: {name}")

    mission = record.mission
    state = mission.status.state
    if state not in {MissionState.DRAFT, MissionState.QUEUED}:
        detail = f"mission {name} is {state.value} and cannot be run"
        if record.recovery_note:
            detail = f"{detail}; {record.recovery_note}"
        raise MissionRunError(detail)

    agents = _load_agents(store, mission)
    agent = agents[0]

    running = mission.model_copy(update={"status": MissionStatus(state=MissionState.RUNNING)})
    store.put_mission(
        MissionRecord(
            mission=running,
            steps_used=record.steps_used,
            spent_zar=record.spent_zar,
        )
    )

    if _cancelled(store, name):
        return _finish_cancelled(store, name)

    if record.steps_used >= agent.spec.limits.max_steps:
        return _fail_limit(store, running, record, STEP_LIMIT_NOTE)

    result = MockModel().complete(running, agent)
    steps_used = record.steps_used + 1
    progress = MissionRecord(
        mission=running,
        last_result=result,
        steps_used=steps_used,
        spent_zar=record.spent_zar,
        pending_requests=result.tool_requests,
    )
    store.put_mission(progress)

    if _cancelled(store, name):
        return _finish_cancelled(store, name, last_result=result, steps_used=steps_used)

    return _process_pending(
        store,
        agent,
        progress,
        gateway=ToolGateway(),
    )


def approve_approval(approval_id: str, store: Store | None = None) -> MissionRecord:
    """Approve one pending action and resume only if the binding still matches."""
    store = store or get_store()
    approval = get_approval(store, approval_id)
    if approval.status != ApprovalStatus.PENDING:
        raise ApprovalError(
            f"approval {approval_id} is {approval.status.value} and cannot be approved"
        )

    record = store.get_mission(approval.mission_name)
    if record is None:
        raise ApprovalError(f"mission not found: {approval.mission_name}")
    if record.mission.status.state == MissionState.CANCELLED:
        mark_approval(store, approval, ApprovalStatus.CANCELLED, reason="mission cancelled")
        raise ApprovalError(f"mission {approval.mission_name} is cancelled")
    if record.mission.status.state != MissionState.AWAITING_APPROVAL:
        raise ApprovalError(
            f"mission {approval.mission_name} is {record.mission.status.state.value} "
            "and is not awaiting approval"
        )
    if not record.pending_requests:
        raise ApprovalError(f"mission {approval.mission_name} has no pending action")

    current = record.pending_requests[0]
    if not binding_matches_request(approval, current):
        mark_approval(
            store,
            approval,
            ApprovalStatus.MISMATCHED,
            reason=MISMATCH_NOTE,
        )
        _audit(
            store,
            event_type=AuditEventType.APPROVAL,
            agent=_agent_name(record.mission),
            mission=approval.mission_name,
            tool=approval.tool_name,
            decision="mismatched",
            reason=MISMATCH_NOTE,
            details={"approvalId": approval.id, "arguments": dict(approval.arguments)},
        )
        _audit(
            store,
            event_type=AuditEventType.DENIAL,
            agent=_agent_name(record.mission),
            mission=approval.mission_name,
            tool=current.name,
            decision="deny",
            reason=MISMATCH_NOTE,
            details={"arguments": dict(current.arguments)},
        )
        failed = record.mission.model_copy(
            update={"status": MissionStatus(state=MissionState.FAILED)}
        )
        updated = MissionRecord(
            mission=failed,
            last_result=record.last_result,
            completion=record.completion,
            recovery_note=record.recovery_note,
            tool_outcomes=record.tool_outcomes
            + (
                ToolResult(
                    name=current.name,
                    allowed=False,
                    invoked=False,
                    reason=MISMATCH_NOTE,
                ),
            ),
            steps_used=record.steps_used,
            spent_zar=record.spent_zar,
            pending_requests=(),
            pending_approval_id=None,
            limit_note=MISMATCH_NOTE,
        )
        store.put_mission(updated)
        return updated

    mark_approval(store, approval, ApprovalStatus.APPROVED)
    _audit(
        store,
        event_type=AuditEventType.APPROVAL,
        agent=_agent_name(record.mission),
        mission=approval.mission_name,
        tool=approval.tool_name,
        decision="approved",
        reason="human approved the bound action",
        details={"approvalId": approval.id, "arguments": dict(approval.arguments)},
    )
    agents = _load_agents(store, record.mission)
    running = record.mission.model_copy(
        update={"status": MissionStatus(state=MissionState.RUNNING)}
    )
    resumed = MissionRecord(
        mission=running,
        last_result=record.last_result,
        completion=record.completion,
        recovery_note=record.recovery_note,
        tool_outcomes=record.tool_outcomes,
        steps_used=record.steps_used,
        spent_zar=record.spent_zar,
        pending_requests=record.pending_requests,
        pending_approval_id=approval.id,
        limit_note=record.limit_note,
    )
    store.put_mission(resumed)
    return _process_pending(
        store,
        agents[0],
        resumed,
        gateway=ToolGateway(),
        approved_fingerprint=approval.fingerprint,
    )


def reject_approval(approval_id: str, store: Store | None = None) -> MissionRecord:
    """Reject one pending action. The bound tool is not invoked."""
    store = store or get_store()
    approval = get_approval(store, approval_id)
    if approval.status != ApprovalStatus.PENDING:
        raise ApprovalError(
            f"approval {approval_id} is {approval.status.value} and cannot be rejected"
        )

    record = store.get_mission(approval.mission_name)
    if record is None:
        raise ApprovalError(f"mission not found: {approval.mission_name}")
    if record.mission.status.state == MissionState.CANCELLED:
        mark_approval(store, approval, ApprovalStatus.CANCELLED, reason="mission cancelled")
        raise ApprovalError(f"mission {approval.mission_name} is cancelled")

    mark_approval(store, approval, ApprovalStatus.REJECTED, reason=REJECT_NOTE)
    _audit(
        store,
        event_type=AuditEventType.APPROVAL,
        agent=_agent_name(record.mission),
        mission=approval.mission_name,
        tool=approval.tool_name,
        decision="rejected",
        reason=REJECT_NOTE,
        details={"approvalId": approval.id, "arguments": dict(approval.arguments)},
    )
    _audit(
        store,
        event_type=AuditEventType.DENIAL,
        agent=_agent_name(record.mission),
        mission=approval.mission_name,
        tool=approval.tool_name,
        decision="deny",
        reason=REJECT_NOTE,
        details={"arguments": dict(approval.arguments)},
    )
    pending_name = (
        record.pending_requests[0].name if record.pending_requests else approval.tool_name
    )
    failed = record.mission.model_copy(
        update={"status": MissionStatus(state=MissionState.FAILED)}
    )
    updated = MissionRecord(
        mission=failed,
        last_result=record.last_result,
        completion=record.completion,
        recovery_note=record.recovery_note,
        tool_outcomes=record.tool_outcomes
        + (
            ToolResult(
                name=pending_name,
                allowed=False,
                invoked=False,
                reason=REJECT_NOTE,
            ),
        ),
        steps_used=record.steps_used,
        spent_zar=record.spent_zar,
        pending_requests=(),
        pending_approval_id=None,
        limit_note=REJECT_NOTE,
    )
    store.put_mission(updated)
    return updated


def cancel_mission(name: str, store: Store | None = None) -> MissionRecord:
    """Stop a running or waiting mission. Remaining tools are not invoked."""
    store = store or get_store()
    record = store.get_mission(name)
    if record is None:
        raise MissionRunError(f"mission not found: {name}")

    state = record.mission.status.state
    if state == MissionState.CANCELLED:
        return record
    if state not in _CANCELLABLE:
        raise MissionRunError(f"mission {name} is {state.value} and cannot be cancelled")

    cancelled_approvals = cancel_pending_for_mission(store, name)
    for item in cancelled_approvals:
        _audit(
            store,
            event_type=AuditEventType.APPROVAL,
            agent=_agent_name(record.mission),
            mission=name,
            tool=item.tool_name,
            decision="cancelled",
            reason="mission cancelled",
            details={"approvalId": item.id, "arguments": dict(item.arguments)},
        )
    cancelled = record.mission.model_copy(
        update={"status": MissionStatus(state=MissionState.CANCELLED)}
    )
    updated = MissionRecord(
        mission=cancelled,
        last_result=record.last_result,
        completion=record.completion,
        recovery_note=record.recovery_note,
        tool_outcomes=record.tool_outcomes,
        steps_used=record.steps_used,
        spent_zar=record.spent_zar,
        pending_requests=(),
        pending_approval_id=None,
        limit_note=CANCEL_NOTE,
    )
    store.put_mission(updated)
    return updated


def mission_status(name: str, store: Store | None = None) -> MissionRecord:
    store = store or get_store()
    record = store.get_mission(name)
    if record is None:
        raise MissionRunError(f"mission not found: {name}")
    return record


def _load_agents(store: Store, mission: Mission) -> list[Agent]:
    agents = []
    for agent_name in mission.spec.assigned_agents:
        agent = store.get_agent(agent_name)
        if agent is None:
            raise MissionRunError(f"assigned agent is not created: {agent_name}")
        if agent.spec.model != MOCK_MODEL_NAME:
            raise MissionRunError(
                f"agent {agent_name} model is {agent.spec.model!r}; "
                "this runtime runs the mock model only"
            )
        agents.append(agent)
    return agents


def _process_pending(
    store: Store,
    agent: Agent,
    record: MissionRecord,
    *,
    gateway: ToolGateway,
    approved_fingerprint: str | None = None,
) -> MissionRecord:
    mission_name = record.mission.metadata.name
    outcomes = list(record.tool_outcomes)
    pending = list(record.pending_requests)
    steps_used = record.steps_used
    spent_zar = record.spent_zar
    result = record.last_result
    fingerprint = approved_fingerprint

    while pending:
        if _cancelled(store, mission_name):
            return _finish_cancelled(
                store,
                mission_name,
                last_result=result,
                tool_outcomes=tuple(outcomes),
                steps_used=steps_used,
                spent_zar=spent_zar,
            )

        if steps_used >= agent.spec.limits.max_steps:
            current = store.get_mission(mission_name) or record
            return _fail_limit(
                store,
                current.mission,
                MissionRecord(
                    mission=current.mission,
                    last_result=result,
                    completion=record.completion,
                    recovery_note=record.recovery_note,
                    tool_outcomes=tuple(outcomes),
                    steps_used=steps_used,
                    spent_zar=spent_zar,
                    pending_requests=tuple(pending),
                ),
                STEP_LIMIT_NOTE,
            )

        request = pending[0]
        running = record.mission.model_copy(
            update={"status": MissionStatus(state=MissionState.RUNNING)}
        )
        _audit(
            store,
            event_type=AuditEventType.TOOL_REQUEST,
            agent=agent.metadata.name,
            mission=mission_name,
            tool=request.name,
            decision="requested",
            reason="model-generated tool request is untrusted",
            details={"arguments": dict(request.arguments)},
        )
        outcome = gateway.handle(
            request,
            agent,
            running,
            spent_zar=spent_zar,
            approved_fingerprint=fingerprint,
        )
        fingerprint = None
        _audit_gateway_outcome(store, agent, mission_name, request, outcome)

        if outcome.review_required:
            approval = create_pending_approval(
                store,
                mission_name=mission_name,
                request=request,
                reason=outcome.reason,
            )
            _audit(
                store,
                event_type=AuditEventType.APPROVAL,
                agent=agent.metadata.name,
                mission=mission_name,
                tool=request.name,
                decision="pending",
                reason=outcome.reason,
                details={"approvalId": approval.id, "arguments": dict(request.arguments)},
            )
            waiting = running.model_copy(
                update={"status": MissionStatus(state=MissionState.AWAITING_APPROVAL)}
            )
            paused = MissionRecord(
                mission=waiting,
                last_result=result,
                completion=record.completion,
                recovery_note=record.recovery_note,
                tool_outcomes=tuple(outcomes),
                steps_used=steps_used,
                spent_zar=spent_zar,
                pending_requests=tuple(pending),
                pending_approval_id=approval.id,
            )
            store.put_mission(paused)
            return paused

        outcomes.append(outcome)
        pending.pop(0)
        steps_used += 1
        if outcome.invoked and outcome.allowed and outcome.reason == "allowed":
            tool = gateway.registry.get(request.name)
            spent_zar += action_cost_zar(tool, request)

        store.put_mission(
            MissionRecord(
                mission=running,
                last_result=result,
                completion=record.completion,
                recovery_note=record.recovery_note,
                tool_outcomes=tuple(outcomes),
                steps_used=steps_used,
                spent_zar=spent_zar,
                pending_requests=tuple(pending),
            )
        )

    if result is None:
        raise MissionRunError(f"mission {mission_name} has no model result")

    finished_running = record.mission.model_copy(
        update={"status": MissionStatus(state=MissionState.RUNNING)}
    )
    check = evaluate_completion(finished_running, result)
    # A mission is completed only when criteria pass. Model self-report is ignored.
    final_state = MissionState.COMPLETED if check.satisfied else MissionState.VERIFYING
    finished = finished_running.model_copy(update={"status": MissionStatus(state=final_state)})
    updated = MissionRecord(
        mission=finished,
        last_result=result,
        completion=check,
        recovery_note=record.recovery_note,
        tool_outcomes=tuple(outcomes),
        steps_used=steps_used,
        spent_zar=spent_zar,
        pending_requests=(),
        pending_approval_id=None,
        limit_note=record.limit_note,
    )
    store.put_mission(updated)
    return updated


def _agent_name(mission: Mission) -> str:
    if mission.spec.assigned_agents:
        return mission.spec.assigned_agents[0]
    return ""


def _audit(
    store: Store,
    *,
    event_type: AuditEventType,
    agent: str,
    mission: str,
    tool: str,
    decision: str,
    reason: str,
    details: dict[str, Any] | None = None,
) -> None:
    record_event(
        store,
        event_type=event_type,
        agent=agent,
        mission=mission,
        tool=tool,
        decision=decision,
        reason=reason,
        details=details,
    )


def _audit_gateway_outcome(
    store: Store,
    agent: Agent,
    mission_name: str,
    request: ToolRequest,
    outcome: ToolResult,
) -> None:
    if outcome.review_required:
        decision = "review"
    elif outcome.allowed and outcome.invoked:
        decision = "allow"
    else:
        decision = "deny"
    _audit(
        store,
        event_type=AuditEventType.POLICY_DECISION,
        agent=agent.metadata.name,
        mission=mission_name,
        tool=request.name,
        decision=decision,
        reason=outcome.reason,
        details={"arguments": dict(request.arguments)},
    )
    if decision == "deny":
        _audit(
            store,
            event_type=AuditEventType.DENIAL,
            agent=agent.metadata.name,
            mission=mission_name,
            tool=request.name,
            decision="deny",
            reason=outcome.reason,
            details={"arguments": dict(request.arguments), "invoked": outcome.invoked},
        )
    if outcome.invoked:
        _audit(
            store,
            event_type=AuditEventType.EXECUTION_RESULT,
            agent=agent.metadata.name,
            mission=mission_name,
            tool=request.name,
            decision="executed" if outcome.reason == "allowed" else "failed",
            reason=outcome.reason,
            details={
                "arguments": dict(request.arguments),
                "output": outcome.output,
                "invoked": True,
            },
        )


def _cancelled(store: Store, name: str) -> bool:
    current = store.get_mission(name)
    return current is not None and current.mission.status.state == MissionState.CANCELLED


def _finish_cancelled(
    store: Store,
    name: str,
    *,
    last_result=None,
    tool_outcomes: tuple[ToolResult, ...] = (),
    steps_used: int = 0,
    spent_zar: float = 0.0,
) -> MissionRecord:
    current = store.get_mission(name)
    if current is None:
        raise MissionRunError(f"mission not found: {name}")
    if current.mission.status.state == MissionState.CANCELLED and not tool_outcomes:
        if current.limit_note == CANCEL_NOTE:
            return current
    cancelled_approvals = cancel_pending_for_mission(store, name)
    for item in cancelled_approvals:
        _audit(
            store,
            event_type=AuditEventType.APPROVAL,
            agent=_agent_name(current.mission),
            mission=name,
            tool=item.tool_name,
            decision="cancelled",
            reason="mission cancelled",
            details={"approvalId": item.id, "arguments": dict(item.arguments)},
        )
    cancelled = current.mission.model_copy(
        update={"status": MissionStatus(state=MissionState.CANCELLED)}
    )
    updated = MissionRecord(
        mission=cancelled,
        last_result=last_result if last_result is not None else current.last_result,
        completion=current.completion,
        recovery_note=current.recovery_note,
        tool_outcomes=tool_outcomes or current.tool_outcomes,
        steps_used=steps_used or current.steps_used,
        spent_zar=spent_zar or current.spent_zar,
        pending_requests=(),
        pending_approval_id=None,
        limit_note=CANCEL_NOTE,
    )
    store.put_mission(updated)
    return updated


def _fail_limit(
    store: Store,
    mission: Mission,
    record: MissionRecord,
    note: str,
) -> MissionRecord:
    failed = mission.model_copy(update={"status": MissionStatus(state=MissionState.FAILED)})
    updated = MissionRecord(
        mission=failed,
        last_result=record.last_result,
        completion=record.completion,
        recovery_note=record.recovery_note,
        tool_outcomes=record.tool_outcomes,
        steps_used=record.steps_used,
        spent_zar=record.spent_zar,
        pending_requests=(),
        pending_approval_id=None,
        limit_note=note,
    )
    store.put_mission(updated)
    return updated
