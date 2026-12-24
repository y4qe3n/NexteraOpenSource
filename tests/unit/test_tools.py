"""Tool registry, deny-by-default policy, and gateway invocation."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from cortex.policies.engine import PolicyEngine
from cortex.runtime.runner import (
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    run_mission,
)
from cortex.store import reset_store
from cortex.tools.base import ToolCapability, ToolContext, ToolRequest
from cortex.tools.gateway import ToolGateway
from cortex.tools.registry import ToolRegistry, ToolRegistryError, default_registry
from schemas.agent import ARES_AGENT, parse_agent
from schemas.mission import SAMPLE_MISSION, parse_mission
from tests.unit.test_runtime import CHECKABLE_MISSION


class MarkerTool:
    """Test double that records invocation. Not shipped in the default registry."""

    name = "local_marker"
    capability = ToolCapability.NONE

    def __init__(self, marker: Path) -> None:
        self.marker = marker
        self.calls = 0

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
        del arguments, context
        self.calls += 1
        self.marker.write_text("invoked", encoding="utf-8")
        return "invoked"


class MessagingSpy:
    """Messaging-capable test double. Default registry does not ship this."""

    name = "notify_channel"
    capability = ToolCapability.MESSAGING

    def __init__(self, marker: Path) -> None:
        self.marker = marker
        self.calls = 0

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
        del arguments, context
        self.calls += 1
        self.marker.write_text("sent", encoding="utf-8")
        return "sent"


def _agent_with_tools(*tools: str, filesystem: str = "workspace-only") -> dict:
    data = deepcopy(ARES_AGENT)
    data["spec"]["permissions"]["allowedTools"] = list(tools)
    data["spec"]["permissions"]["filesystem"] = filesystem
    return data


def _mission_with_request(
    tool_name: str,
    arguments: dict | None = None,
    *,
    allowed: list[str] | None = None,
    filesystem: str = "workspace-only",
    messaging: str = "denied",
) -> dict:
    data = deepcopy(CHECKABLE_MISSION)
    data["metadata"]["name"] = "tool-policy-mission"
    data["spec"]["permissionPolicy"] = {
        "filesystem": filesystem,
        "network": "denied",
        "messaging": messaging,
        "purchases": "denied",
        "allowedTools": list(allowed or []),
    }
    data["spec"]["inputs"] = {
        "leadName": "Example Corp",
        "toolRequests": [{"name": tool_name, "arguments": arguments or {}}],
    }
    return data


def test_default_registry_has_safe_local_tools_only() -> None:
    registry = default_registry()

    assert registry.names() == ("echo", "write_workspace_file")
    assert "shell" not in registry
    assert "send_message" not in registry


def test_registry_refuses_shell_and_network_tools() -> None:
    registry = ToolRegistry()

    class Forbidden:
        capability = ToolCapability.NONE

        def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
            del arguments, context
            return "no"

    for name in ("shell", "curl", "send_message"):
        tool = Forbidden()
        tool.name = name  # type: ignore[attr-defined]
        with pytest.raises(ToolRegistryError, match="forbidden"):
            registry.register(tool)


def test_policy_denies_by_default() -> None:
    agent = parse_agent(ARES_AGENT)
    mission = parse_mission(SAMPLE_MISSION)
    decision = PolicyEngine(default_registry()).evaluate("echo", agent, mission)

    assert decision.allowed is False
    assert "allow list" in decision.reason


def test_permitted_echo_runs(tmp_path: Path) -> None:
    agent = _agent_with_tools("echo")
    mission = _mission_with_request("echo", {"text": "hello-cortex"}, allowed=["echo"])
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    assert len(record.tool_outcomes) == 1
    outcome = record.tool_outcomes[0]
    assert outcome.allowed is True
    assert outcome.invoked is True
    assert outcome.output == "hello-cortex"
    assert list(tmp_path.joinpath("workspace").glob("*")) == []


def test_permitted_workspace_write_runs(tmp_path: Path) -> None:
    agent = _agent_with_tools("write_workspace_file")
    mission = _mission_with_request(
        "write_workspace_file",
        {"path": "notes/brief.txt", "content": "qualified"},
        allowed=["write_workspace_file"],
    )
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    written = tmp_path / "workspace" / "notes" / "brief.txt"
    assert record.tool_outcomes[0].invoked is True
    assert written.is_file()
    assert written.read_text(encoding="utf-8") == "qualified"


def test_unlisted_tool_is_denied_with_no_side_effect(tmp_path: Path) -> None:
    marker = tmp_path / "marker.txt"
    spy = MarkerTool(marker)
    registry = ToolRegistry()
    registry.register(spy)
    gateway = ToolGateway(registry=registry, workspace=tmp_path / "workspace")
    agent = parse_agent(_agent_with_tools())
    mission = parse_mission(_mission_with_request("local_marker", allowed=[]))

    outcome = gateway.handle(ToolRequest(name="local_marker"), agent, mission)

    assert outcome.allowed is False
    assert outcome.invoked is False
    assert spy.calls == 0
    assert not marker.exists()


def test_messaging_tool_is_denied_with_no_side_effect(tmp_path: Path) -> None:
    marker = tmp_path / "sent.txt"
    spy = MessagingSpy(marker)
    registry = ToolRegistry()
    registry.register(spy)
    gateway = ToolGateway(registry=registry, workspace=tmp_path / "workspace")
    agent_data = _agent_with_tools("notify_channel")
    agent_data["spec"]["permissions"]["messaging"] = "denied"
    mission = parse_mission(
        _mission_with_request(
            "notify_channel",
            allowed=["notify_channel"],
            messaging="denied",
        )
    )

    outcome = gateway.handle(
        ToolRequest(name="notify_channel", arguments={"text": "hello"}),
        parse_agent(agent_data),
        mission,
    )

    assert outcome.allowed is False
    assert outcome.invoked is False
    assert "messaging" in outcome.reason
    assert spy.calls == 0
    assert not marker.exists()


def test_runtime_denies_unregistered_messaging_request(tmp_path: Path) -> None:
    agent = _agent_with_tools("echo")
    mission = _mission_with_request(
        "send_message",
        {"to": "lead@examplecorp.test", "body": "hello"},
        allowed=["echo", "send_message"],
    )
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    outcome = record.tool_outcomes[0]
    assert outcome.allowed is False
    assert outcome.invoked is False
    assert "not registered" in outcome.reason
    workspace = tmp_path / "workspace"
    assert not workspace.exists() or list(workspace.rglob("*")) == []


def test_mission_policy_must_also_allow_the_tool(tmp_path: Path) -> None:
    agent = _agent_with_tools("write_workspace_file")
    mission = _mission_with_request(
        "write_workspace_file",
        {"path": "secret.txt", "content": "nope"},
        allowed=[],
    )
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    assert record.tool_outcomes[0].invoked is False
    assert "mission allow list" in record.tool_outcomes[0].reason
    assert not (tmp_path / "workspace" / "secret.txt").exists()


def test_agent_policy_must_also_allow_the_tool(tmp_path: Path) -> None:
    agent = _agent_with_tools()
    mission = _mission_with_request(
        "write_workspace_file",
        {"path": "secret.txt", "content": "nope"},
        allowed=["write_workspace_file"],
    )
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    assert record.tool_outcomes[0].invoked is False
    assert "agent allow list" in record.tool_outcomes[0].reason
    assert not (tmp_path / "workspace" / "secret.txt").exists()


def test_filesystem_denied_blocks_write_even_when_allowlisted(tmp_path: Path) -> None:
    agent = _agent_with_tools("write_workspace_file", filesystem="denied")
    mission = _mission_with_request(
        "write_workspace_file",
        {"path": "secret.txt", "content": "nope"},
        allowed=["write_workspace_file"],
        filesystem="workspace-only",
    )
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    assert record.tool_outcomes[0].invoked is False
    assert "filesystem" in record.tool_outcomes[0].reason
    assert not (tmp_path / "workspace" / "secret.txt").exists()


def test_workspace_write_cannot_escape(tmp_path: Path) -> None:
    agent = _agent_with_tools("write_workspace_file")
    mission = _mission_with_request(
        "write_workspace_file",
        {"path": "../outside.txt", "content": "escaped"},
        allowed=["write_workspace_file"],
    )
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)

    record = run_mission("tool-policy-mission")

    assert record.tool_outcomes[0].invoked is True
    assert record.tool_outcomes[0].reason.startswith("tool failed")
    assert not (tmp_path / "outside.txt").exists()
    assert not (tmp_path / "workspace" / "outside.txt").exists()


def test_denial_is_persisted_with_the_mission() -> None:
    agent = _agent_with_tools("echo")
    mission = _mission_with_request("send_message", allowed=["echo"])
    create_agent_from_mapping(agent)
    create_mission_from_mapping(mission)
    ran = run_mission("tool-policy-mission")
    assert ran.tool_outcomes[0].invoked is False

    reset_store()
    restored = mission_status("tool-policy-mission")

    assert restored.tool_outcomes
    assert restored.tool_outcomes[0].name == "send_message"
    assert restored.tool_outcomes[0].allowed is False
    assert restored.tool_outcomes[0].invoked is False
    assert "not registered" in restored.tool_outcomes[0].reason
