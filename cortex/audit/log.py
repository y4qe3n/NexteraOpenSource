"""Append and list audit events. Private model reasoning is stripped."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any

from cortex.audit.models import FORBIDDEN_DETAIL_KEYS, AuditEvent, AuditEventType
from cortex.policies.engine import POLICY_VERSION
from cortex.store import Store


def new_audit_id() -> str:
    return f"aud_{secrets.token_hex(6)}"


def record_event(
    store: Store,
    *,
    event_type: AuditEventType | str,
    agent: str,
    mission: str,
    tool: str,
    decision: str,
    reason: str,
    details: dict[str, Any] | None = None,
    policy_version: str = POLICY_VERSION,
) -> AuditEvent:
    """Persist one audit event. Reasoning-like detail keys are dropped."""
    kind = event_type if isinstance(event_type, AuditEventType) else AuditEventType(event_type)
    event = AuditEvent(
        id=new_audit_id(),
        timestamp=datetime.now(timezone.utc).isoformat(),
        event_type=kind,
        agent=agent or "",
        mission=mission or "",
        tool=tool or "",
        decision=decision or "",
        reason=reason or "",
        policy_version=policy_version or POLICY_VERSION,
        details=_public_details(details),
    )
    store.append_audit_event(event)
    return event


def list_events(
    store: Store,
    *,
    mission_name: str | None = None,
) -> list[AuditEvent]:
    return store.list_audit_events(mission_name=mission_name)


def _public_details(details: dict[str, Any] | None) -> dict[str, Any]:
    if not details:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in details.items():
        if str(key) in FORBIDDEN_DETAIL_KEYS:
            continue
        cleaned[str(key)] = _drop_forbidden(value)
    return cleaned


def _drop_forbidden(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): _drop_forbidden(item)
            for key, item in value.items()
            if str(key) not in FORBIDDEN_DETAIL_KEYS
        }
    if isinstance(value, list):
        return [_drop_forbidden(item) for item in value]
    return value
