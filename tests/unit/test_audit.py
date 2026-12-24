"""Day 6: audit events and redacted export."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

from typer.testing import CliRunner

from cortex.audit.export import export_audit
from cortex.audit.log import list_events, record_event
from cortex.audit.models import AuditEventType
from cortex.audit.redact import REDACTED
from cortex.cli import app
from cortex.policies.engine import POLICY_VERSION
from cortex.runtime.runner import (
    create_agent_from_mapping,
    create_mission_from_mapping,
    run_mission,
)
from cortex.store import get_store, reset_store
from schemas.agent import ARES_AGENT
from tests.unit.test_runtime import CHECKABLE_MISSION

runner = CliRunner()

SECRET_KEY = "sk-live-CORTEXSECRET99"
PASSWORD = "hunter2-raw-password"


def _agent_with_echo() -> dict:
    data = deepcopy(ARES_AGENT)
    data["spec"]["permissions"]["allowedTools"] = ["echo"]
    return data


def _mission_with_secret_echo() -> dict:
    data = deepcopy(CHECKABLE_MISSION)
    data["metadata"]["name"] = "audit-mission"
    data["spec"]["permissionPolicy"] = {
        "filesystem": "denied",
        "network": "denied",
        "messaging": "denied",
        "purchases": "denied",
        "allowedTools": ["echo"],
    }
    data["spec"]["inputs"] = {
        "leadName": "Example Corp",
        "toolRequests": [
            {
                "name": "echo",
                "arguments": {
                    "text": "hello",
                    "api_key": SECRET_KEY,
                    "password": PASSWORD,
                    "note": f"Authorization: Bearer {SECRET_KEY}",
                },
            }
        ],
    }
    return data


def test_runtime_records_tool_policy_and_execution_events() -> None:
    create_agent_from_mapping(_agent_with_echo())
    create_mission_from_mapping(_mission_with_secret_echo())
    run_mission("audit-mission")

    events = list_events(get_store(), mission_name="audit-mission")
    kinds = {item.event_type for item in events}

    assert AuditEventType.TOOL_REQUEST in kinds
    assert AuditEventType.POLICY_DECISION in kinds
    assert AuditEventType.EXECUTION_RESULT in kinds
    for item in events:
        assert item.agent == "ares"
        assert item.mission == "audit-mission"
        assert item.tool == "echo"
        assert item.decision
        assert item.reason
        assert item.policy_version == POLICY_VERSION
        blob = json.dumps(item.details)
        assert "reasoning" not in blob
        assert "chain_of_thought" not in blob


def test_audit_does_not_store_private_reasoning() -> None:
    record_event(
        get_store(),
        event_type=AuditEventType.POLICY_DECISION,
        agent="ares",
        mission="audit-mission",
        tool="echo",
        decision="allow",
        reason="allowed",
        details={
            "arguments": {"text": "ok"},
            "reasoning": "the model privately decided to allow this",
            "chain_of_thought": "hidden scratch work",
        },
    )

    stored = list_events(get_store())[-1]
    assert "reasoning" not in stored.details
    assert "chain_of_thought" not in stored.details
    assert stored.details["arguments"]["text"] == "ok"


def test_audit_export_redacts_secrets_and_credentials(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent_with_echo())
    create_mission_from_mapping(_mission_with_secret_echo())
    run_mission("audit-mission")

    exported = export_audit(get_store(), mission_name="audit-mission")
    payload = json.loads(exported)

    assert payload["redacted"] is True
    assert payload["eventCount"] >= 3
    assert SECRET_KEY not in exported
    assert PASSWORD not in exported
    assert "hunter2-raw-password" not in exported
    dumped = json.dumps(payload)
    assert REDACTED in dumped
    for event in payload["events"]:
        details = event.get("details") or {}
        arguments = details.get("arguments") or {}
        if "api_key" in arguments:
            assert arguments["api_key"] == REDACTED
        if "password" in arguments:
            assert arguments["password"] == REDACTED


def test_cli_audit_export_writes_redacted_history(tmp_path: Path) -> None:
    create_agent_from_mapping(_agent_with_echo())
    create_mission_from_mapping(_mission_with_secret_echo())
    run_mission("audit-mission")
    target = tmp_path / "audit.json"

    result = runner.invoke(app, ["audit", "export", "--output", str(target)])

    assert result.exit_code == 0, result.output
    assert target.is_file()
    text = target.read_text(encoding="utf-8")
    assert SECRET_KEY not in text
    assert PASSWORD not in text
    payload = json.loads(text)
    assert payload["kind"] == "AuditExport"
    assert payload["redacted"] is True
    assert payload["events"]


def test_audit_events_survive_restart() -> None:
    create_agent_from_mapping(_agent_with_echo())
    create_mission_from_mapping(_mission_with_secret_echo())
    run_mission("audit-mission")
    before = list_events(get_store(), mission_name="audit-mission")
    assert before

    reset_store()
    after = list_events(get_store(), mission_name="audit-mission")

    assert len(after) == len(before)
    assert after[0].policy_version == POLICY_VERSION
