"""Write a redacted audit history for operators."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortex.audit.log import list_events
from cortex.audit.models import AuditEvent
from cortex.audit.redact import redact_value
from cortex.store import Store


def event_to_export_dict(event: AuditEvent) -> dict[str, Any]:
    """Serialize one event with secrets and credentials redacted."""
    payload = {
        "id": event.id,
        "timestamp": event.timestamp,
        "eventType": event.event_type.value,
        "agent": event.agent,
        "mission": event.mission,
        "tool": event.tool,
        "decision": event.decision,
        "reason": redact_value(event.reason),
        "policyVersion": event.policy_version,
        "details": redact_value(event.details),
    }
    return payload


def build_export(
    store: Store,
    *,
    mission_name: str | None = None,
) -> dict[str, Any]:
    events = [event_to_export_dict(item) for item in list_events(store, mission_name=mission_name)]
    return {
        "kind": "AuditExport",
        "redacted": True,
        "mission": mission_name,
        "eventCount": len(events),
        "events": events,
    }


def export_audit(
    store: Store,
    *,
    mission_name: str | None = None,
    output: Path | None = None,
) -> str:
    """Return redacted JSON. Write it to ``output`` when a path is given."""
    payload = json.dumps(build_export(store, mission_name=mission_name), indent=2, sort_keys=True)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload + "\n", encoding="utf-8")
    return payload
