"""Day 5: parameter-bound approval, reject, cancel, step limits, and R0."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from cortex.approvals.models import ApprovalStatus
from cortex.approvals.service import list_approvals
from cortex.cli import app
from cortex.runtime.runner import (
    STEP_LIMIT_NOTE,
    cancel_mission,
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    run_mission,
)
from cortex.store import MissionRecord, get_store, reset_store
from cortex.tools.base import ToolCapability, ToolContext, ToolRequest
from cortex.tools.gateway import ToolGateway
from cortex.tools.registry import ToolRegistry
from schemas.agent import ARES_AGENT, parse_agent
from schemas.mission import MissionState, MissionStatus, parse_mission
from tests.unit.test_runtime import CHECKABLE_MISSION

runner = CliRunner()


class PaidMarkerTool:
    """Local test double that would spend money. Not shipped."""

    name = "paid_marker"
    capability = ToolCapability.NONE
    cost_zar = 1

    def __init__(self, marker: Path) -> None:
        self.marker = marker
        self.calls = 0

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
        del arguments, context
        self.calls += 1
        self.marker.write_text("paid", encoding="utf-8")
        return "paid"


def _agent(*, tools: list[str], max_steps: int = 30, filesystem: str = "workspace-only") -> dict:
    data = deepcopy(ARES_AGENT)
    data["spec"]["permissions"]["allowedTools"] = list(tools)
    data["spec"]["permissions"]["filesystem"] = filesystem
    data["spec"]["limits"]["maxSteps"] = max_steps
    data["spec"]["limits"]["budgetZAR"] = 0
    return data


def _mission(
    *,
    name: str = "approval-mission",
    tool_name: str,
    arguments: dict | None = None,
    allowed: list[str] | None = None,
    review: bool = True,
    extra_requests: list[dict] | None = None,
) -> dict:
    data = deepcopy(CHECKABLE_MISSION)
    data["metadata"]["name"] = name
    data["spec"]["permissionPolicy"] = {
        "filesystem": "workspace-only",
        "network": "denied",
        "messaging": "denied",
        "purchases": "denied",
        "allowedTools": list(allowed or [tool_name]),
    }
    requests = [{"name": tool_name, "arguments": arguments or {}}]
    if extra_requests:
        requests.extend(extra_requests)
    data["spec"]["inputs"] = {"leadName": "Example Corp", "toolRequests": requests}
    data["spec"]["requiredApprovals"] = (
        [{"action": tool_name, "reason": "Sensitive action needs a human."}] if review else []
    )
    data["spec"]["budget"] = {"amountZAR": 0}
    return data


def _pending_id(mission_name: str = "approval-mission") -> str:
    pending = [
        item
        for item in list_approvals(get_store(), mission_name=mission_name, pending_only=True)
    ]
    assert len(pending) == 1
    return pending[0].id


def test_review_pauses_and_does_not_run_the_tool(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"]))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={"path": "notes/brief.txt", "content": "secret", "recipient": "lead-a"},
        )
    )

    record = run_mission("approval-mission")

    assert record.mission.status.state == MissionState.AWAITING_APPROVAL
    assert record.pending_approval_id
    assert record.tool_outcomes == ()
    assert not (tmp_path / "workspace" / "notes" / "brief.txt").exists()
    approval = get_store().get_approval(record.pending_approval_id)
    assert approval is not None
    assert approval.status == ApprovalStatus.PENDING
    assert approval.tool_name == "write_workspace_file"
    assert approval.arguments["path"] == "notes/brief.txt"
    assert approval.arguments["content"] == "secret"
    assert approval.arguments["recipient"] == "lead-a"


def test_approve_runs_the_bound_action(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"]))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={"path": "notes/brief.txt", "content": "qualified"},
        )
    )
    paused = run_mission("approval-mission")
    approval_id = paused.pending_approval_id
    assert approval_id

    listed = runner.invoke(app, ["approval", "list"])
    assert listed.exit_code == 0, listed.output
    assert approval_id in listed.output
    assert "pending" in listed.output

    approved = runner.invoke(app, ["approval", "approve", approval_id])
    assert approved.exit_code == 0, approved.output
    assert "approval-mission: completed" in approved.output

    written = tmp_path / "workspace" / "notes" / "brief.txt"
    assert written.is_file()
    assert written.read_text(encoding="utf-8") == "qualified"
    stored = get_store().get_approval(approval_id)
    assert stored is not None
    assert stored.status == ApprovalStatus.APPROVED


def test_reject_leaves_the_action_unexecuted(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"]))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={"path": "notes/brief.txt", "content": "nope"},
        )
    )
    paused = run_mission("approval-mission")
    approval_id = paused.pending_approval_id
    assert approval_id

    rejected = runner.invoke(app, ["approval", "reject", approval_id])
    assert rejected.exit_code == 0, rejected.output
    assert "approval-mission: failed" in rejected.output

    assert not (tmp_path / "workspace" / "notes" / "brief.txt").exists()
    record = mission_status("approval-mission")
    assert record.tool_outcomes
    assert record.tool_outcomes[-1].invoked is False
    stored = get_store().get_approval(approval_id)
    assert stored is not None
    assert stored.status == ApprovalStatus.REJECTED


def test_parameter_mismatch_does_not_execute(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"]))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={
                "path": "notes/original.txt",
                "content": "original-payload",
                "recipient": "lead-a",
            },
        )
    )
    paused = run_mission("approval-mission")
    approval_id = paused.pending_approval_id
    assert approval_id

    store = get_store()
    record = store.get_mission("approval-mission")
    assert record is not None
    mutated = ToolRequest(
        name="write_workspace_file",
        arguments={
            "path": "notes/changed.txt",
            "content": "changed-payload",
            "recipient": "lead-b",
        },
    )
    store.put_mission(
        MissionRecord(
            mission=record.mission,
            last_result=record.last_result,
            completion=record.completion,
            recovery_note=record.recovery_note,
            tool_outcomes=record.tool_outcomes,
            steps_used=record.steps_used,
            spent_zar=record.spent_zar,
            pending_requests=(mutated,),
            pending_approval_id=record.pending_approval_id,
            limit_note=record.limit_note,
        )
    )

    approved = runner.invoke(app, ["approval", "approve", approval_id])
    combined = approved.output + (approved.stderr or "")
    assert approved.exit_code == 0, combined
    assert "approval-mission: failed" in approved.output
    assert "parameters changed" in approved.output

    workspace = tmp_path / "workspace"
    assert not (workspace / "notes" / "original.txt").exists()
    assert not (workspace / "notes" / "changed.txt").exists()
    stored = store.get_approval(approval_id)
    assert stored is not None
    assert stored.status == ApprovalStatus.MISMATCHED
    final = mission_status("approval-mission")
    assert final.tool_outcomes[-1].invoked is False


def test_cancel_stops_waiting_mission(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"]))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={"path": "notes/brief.txt", "content": "nope"},
        )
    )
    paused = run_mission("approval-mission")
    approval_id = paused.pending_approval_id
    assert approval_id

    cancelled = runner.invoke(app, ["mission", "cancel", "approval-mission"])
    assert cancelled.exit_code == 0, cancelled.output
    assert "approval-mission: cancelled" in cancelled.output
    assert not (tmp_path / "workspace" / "notes" / "brief.txt").exists()

    approve_after = runner.invoke(app, ["approval", "approve", approval_id])
    combined = approve_after.output + (approve_after.stderr or "")
    assert approve_after.exit_code == 1
    assert "cancelled" in combined
    assert not (tmp_path / "workspace" / "notes" / "brief.txt").exists()
    stored = get_store().get_approval(approval_id)
    assert stored is not None
    assert stored.status == ApprovalStatus.CANCELLED


def test_cancel_stops_running_mission() -> None:
    create_agent_from_mapping(_agent(tools=["echo"]))
    create_mission_from_mapping(_mission(tool_name="echo", arguments={"text": "hi"}, review=False))
    store = get_store()
    record = store.get_mission("approval-mission")
    assert record is not None
    running = record.mission.model_copy(update={"status": MissionStatus(state=MissionState.RUNNING)})
    store.put_mission(MissionRecord(mission=running))

    cancelled = cancel_mission("approval-mission")

    assert cancelled.mission.status.state == MissionState.CANCELLED
    assert cancelled.mission.status.state != MissionState.COMPLETED


def test_step_limit_stops_remaining_tools(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"], max_steps=1))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={"path": "notes/brief.txt", "content": "too-late"},
            review=False,
        )
    )

    record = run_mission("approval-mission")

    assert record.mission.status.state == MissionState.FAILED
    assert record.limit_note == STEP_LIMIT_NOTE
    assert record.steps_used == 1
    assert not (tmp_path / "workspace" / "notes" / "brief.txt").exists()
    assert all(not item.invoked for item in record.tool_outcomes)


def test_r0_budget_denies_spend_with_no_side_effect(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["write_workspace_file"]))
    create_mission_from_mapping(
        _mission(
            tool_name="write_workspace_file",
            arguments={
                "path": "notes/paid.txt",
                "content": "should-not-write",
                "costZAR": 5,
            },
            review=False,
        )
    )

    record = run_mission("approval-mission")

    assert record.tool_outcomes
    outcome = record.tool_outcomes[0]
    assert outcome.allowed is False
    assert outcome.invoked is False
    assert "R0 budget" in outcome.reason
    assert not (tmp_path / "workspace" / "notes" / "paid.txt").exists()
    assert record.spent_zar == 0


def test_r0_gateway_denies_paid_tool(tmp_path: Path) -> None:
    marker = tmp_path / "paid.txt"
    spy = PaidMarkerTool(marker)
    registry = ToolRegistry()
    registry.register(spy)
    gateway = ToolGateway(registry=registry, workspace=tmp_path / "workspace")
    agent = parse_agent(_agent(tools=["paid_marker"]))
    mission = parse_mission(
        _mission(tool_name="paid_marker", allowed=["paid_marker"], review=False)
    )

    outcome = gateway.handle(ToolRequest(name="paid_marker"), agent, mission)

    assert outcome.allowed is False
    assert outcome.invoked is False
    assert "R0 budget" in outcome.reason
    assert spy.calls == 0
    assert not marker.exists()


def test_awaiting_approval_survives_restart(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent(tools=["echo"]))
    create_mission_from_mapping(
        _mission(tool_name="echo", arguments={"text": "hold", "recipient": "lead-a"})
    )
    paused = run_mission("approval-mission")
    approval_id = paused.pending_approval_id
    assert approval_id

    reset_store()
    restored = mission_status("approval-mission")

    assert restored.mission.status.state == MissionState.AWAITING_APPROVAL
    assert restored.pending_approval_id == approval_id
    stored = get_store().get_approval(approval_id)
    assert stored is not None
    assert stored.status == ApprovalStatus.PENDING
    assert stored.arguments["recipient"] == "lead-a"
    workspace = tmp_path / "workspace"
    assert not workspace.exists() or list(workspace.rglob("*")) == []
