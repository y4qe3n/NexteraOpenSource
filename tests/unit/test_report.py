"""Day 6: structured completion report. Criteria decide completion."""

from __future__ import annotations

from typer.testing import CliRunner

from cortex.cli import app
from cortex.runtime.report import build_completion_report
from cortex.runtime.runner import (
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    run_mission,
)
from cortex.store import reset_store
from schemas.agent import ARES_AGENT
from schemas.mission import SAMPLE_MISSION, MissionState
from tests.unit.test_runtime import CHECKABLE_MISSION

runner = CliRunner()


def test_completed_mission_produces_structured_report() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(CHECKABLE_MISSION)

    record = run_mission("qualify-mock-note")
    report = build_completion_report(record)

    assert record.mission.status.state == MissionState.COMPLETED
    assert report is not None
    assert report.objective == CHECKABLE_MISSION["spec"]["objective"]
    assert report.status == "completed"
    assert report.completed is True
    assert report.claimed_finished is True
    assert report.criteria
    assert all(item.passed for item in report.criteria)
    assert "deliverable:qualification-note" in report.artifacts


def test_verifying_mission_report_is_not_completed() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(SAMPLE_MISSION)

    record = run_mission("qualify-inbound-lead")
    report = build_completion_report(record)

    assert record.last_result is not None
    assert record.last_result.claimed_finished is True
    assert record.mission.status.state == MissionState.VERIFYING
    assert report is not None
    assert report.completed is False
    assert report.status == "verifying"
    assert any(not item.passed for item in report.criteria)
    assert any("human" in item.criterion.lower() and not item.passed for item in report.criteria)


def test_claimed_finished_does_not_make_report_completed() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(SAMPLE_MISSION)
    record = run_mission("qualify-inbound-lead")
    report = build_completion_report(record)

    assert report is not None
    assert report.claimed_finished is True
    assert report.completed is False
    assert record.mission.status.state != MissionState.COMPLETED


def test_cli_mission_report_prints_criteria_and_artifacts() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(CHECKABLE_MISSION)
    run_mission("qualify-mock-note")

    result = runner.invoke(app, ["mission", "report", "qualify-mock-note"])

    assert result.exit_code == 0, result.output
    assert "objective: Produce a mock qualification note." in result.output
    assert "status: completed" in result.output
    assert "completed: true" in result.output
    assert "pass: qualification-note is present in the mock result" in result.output
    assert "deliverable:qualification-note" in result.output


def test_report_survives_restart() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(CHECKABLE_MISSION)
    run_mission("qualify-mock-note")

    reset_store()
    restored = mission_status("qualify-mock-note")
    report = build_completion_report(restored)

    assert restored.mission.status.state == MissionState.COMPLETED
    assert report is not None
    assert report.completed is True
    assert all(item.passed for item in report.criteria)


def test_draft_mission_has_no_report() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(CHECKABLE_MISSION)

    result = runner.invoke(app, ["mission", "report", "qualify-mock-note"])
    combined = result.output + (result.stderr or "")

    assert result.exit_code == 1
    assert "no completion report" in combined
