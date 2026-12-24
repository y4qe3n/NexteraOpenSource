"""Create and resolve parameter-bound approvals."""

from __future__ import annotations

import secrets
from typing import Any

from cortex.approvals.binding import action_fingerprint, arguments_match
from cortex.approvals.models import Approval, ApprovalStatus
from cortex.store import Store
from cortex.tools.base import ToolRequest


class ApprovalError(ValueError):
    """Raised when an approval cannot be listed, approved, or rejected."""


def new_approval_id() -> str:
    return f"apr_{secrets.token_hex(6)}"


def create_pending_approval(
    store: Store,
    *,
    mission_name: str,
    request: ToolRequest,
    reason: str | None = None,
) -> Approval:
    arguments = dict(request.arguments) if isinstance(request.arguments, dict) else {}
    approval = Approval(
        id=new_approval_id(),
        mission_name=mission_name,
        tool_name=request.name,
        arguments=arguments,
        fingerprint=action_fingerprint(request.name, arguments),
        status=ApprovalStatus.PENDING,
        reason=reason,
    )
    store.put_approval(approval)
    return approval


def list_approvals(
    store: Store,
    *,
    mission_name: str | None = None,
    pending_only: bool = False,
) -> list[Approval]:
    items = store.list_approvals(mission_name=mission_name)
    if pending_only:
        return [item for item in items if item.status == ApprovalStatus.PENDING]
    return items


def get_approval(store: Store, approval_id: str) -> Approval:
    approval = store.get_approval(approval_id)
    if approval is None:
        raise ApprovalError(f"approval not found: {approval_id}")
    return approval


def mark_approval(
    store: Store,
    approval: Approval,
    status: ApprovalStatus,
    reason: str | None = None,
) -> Approval:
    updated = Approval(
        id=approval.id,
        mission_name=approval.mission_name,
        tool_name=approval.tool_name,
        arguments=dict(approval.arguments),
        fingerprint=approval.fingerprint,
        status=status,
        reason=reason if reason is not None else approval.reason,
    )
    store.put_approval(updated)
    return updated


def cancel_pending_for_mission(store: Store, mission_name: str) -> list[Approval]:
    cancelled: list[Approval] = []
    for item in store.list_approvals(mission_name=mission_name):
        if item.status != ApprovalStatus.PENDING:
            continue
        cancelled.append(
            mark_approval(
                store,
                item,
                ApprovalStatus.CANCELLED,
                reason="mission cancelled",
            )
        )
    return cancelled


def binding_matches_request(approval: Approval, request: ToolRequest) -> bool:
    arguments: dict[str, Any] = (
        dict(request.arguments) if isinstance(request.arguments, dict) else {}
    )
    if request.name != approval.tool_name:
        return False
    return arguments_match(request.name, arguments, approval.fingerprint)
