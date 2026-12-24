"""Typer CLI commands for create, mock run, status, and doctor."""

import json
from copy import deepcopy
from pathlib import Path

import yaml
from typer.testing import CliRunner

from cortex.cli import app
from schemas.agent import ARES_AGENT
from schemas.mission import SAMPLE_MISSION
from tests.unit.test_runtime import CHECKABLE_MISSION

runner = CliRunner()
EXAMPLES = Path(__file__).resolve().parents[2] / "schemas" / "examples"


def _write_json(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _write_yaml(path: Path, data: dict) -> Path:
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_doctor_succeeds() -> None:
    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0, result.output
    assert "python: ok" in result.output
    assert "mock-model: ok" in result.output
    assert "sqlite: ok" in result.output
    assert "tools: ok" in result.output
    assert "paid-apis: ok" in result.output


def test_agent_create_from_json_example() -> None:
    result = runner.invoke(app, ["agent", "create", str(EXAMPLES / "ares.agent.json")])

    assert result.exit_code == 0, result.output
    assert "created agent ares" in result.output


def test_agent_create_from_yaml(tmp_path: Path) -> None:
    path = _write_yaml(tmp_path / "ares.agent.yaml", ARES_AGENT)

    result = runner.invoke(app, ["agent", "create", str(path)])

    assert result.exit_code == 0, result.output
    assert "created agent ares" in result.output


def test_agent_create_rejects_invalid_document(tmp_path: Path) -> None:
    data = deepcopy(ARES_AGENT)
    del data["metadata"]["name"]
    path = _write_json(tmp_path / "bad.agent.json", data)

    result = runner.invoke(app, ["agent", "create", str(path)])

    combined = result.output + (result.stderr or "")
    assert result.exit_code == 1
    assert "invalid agent" in combined


def test_mission_create_run_and_status_sample(tmp_path: Path) -> None:
    agent = runner.invoke(app, ["agent", "create", str(EXAMPLES / "ares.agent.json")])
    assert agent.exit_code == 0, agent.output

    created = runner.invoke(
        app,
        ["mission", "create", str(EXAMPLES / "qualify-inbound-lead.mission.json")],
    )
    assert created.exit_code == 0, created.output
    assert "created mission qualify-inbound-lead" in created.output

    ran = runner.invoke(app, ["mission", "run", "qualify-inbound-lead"])
    assert ran.exit_code == 0, ran.output
    assert "qualify-inbound-lead: verifying" in ran.output
    assert "claimed_finished: true" in ran.output
    assert "completion: unmet" in ran.output

    status = runner.invoke(app, ["mission", "status", "qualify-inbound-lead"])
    assert status.exit_code == 0, status.output
    assert "qualify-inbound-lead: verifying" in status.output
    assert "completed" not in status.output.splitlines()[0]


def test_mission_run_completes_when_criteria_are_machine_checkable(tmp_path: Path) -> None:
    runner.invoke(app, ["agent", "create", str(EXAMPLES / "ares.agent.json")])
    path = _write_json(tmp_path / "qualify-mock-note.mission.json", CHECKABLE_MISSION)

    created = runner.invoke(app, ["mission", "create", str(path)])
    assert created.exit_code == 0, created.output

    ran = runner.invoke(app, ["mission", "run", "qualify-mock-note"])
    assert ran.exit_code == 0, ran.output
    assert "qualify-mock-note: completed" in ran.output
    assert "completion: criteria satisfied" in ran.output


def test_mission_status_unknown_name() -> None:
    result = runner.invoke(app, ["mission", "status", "missing-mission"])

    combined = result.output + (result.stderr or "")
    assert result.exit_code == 1
    assert "mission not found" in combined


def test_help_lists_required_commands() -> None:
    root = runner.invoke(app, ["--help"])
    agent = runner.invoke(app, ["agent", "--help"])
    mission = runner.invoke(app, ["mission", "--help"])

    assert root.exit_code == 0
    assert "doctor" in root.output
    assert "agent" in root.output
    assert "mission" in root.output
    assert "approval" in root.output
    assert "create" in agent.output
    approval = runner.invoke(app, ["approval", "--help"])
    assert "create" in mission.output
    assert "run" in mission.output
    assert "status" in mission.output
    assert "cancel" in mission.output
    assert "report" in mission.output
    assert approval.exit_code == 0
    assert "list" in approval.output
    assert "approve" in approval.output
    assert "reject" in approval.output
    audit = runner.invoke(app, ["audit", "--help"])
    assert "audit" in root.output
    assert audit.exit_code == 0
    assert "export" in audit.output
