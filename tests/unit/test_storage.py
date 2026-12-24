"""SQLite persistence across a new storage connection (process restart)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from cortex.runtime.runner import (
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    run_mission,
)
from cortex.storage.sqlite import INTERRUPTED_RECOVERY_NOTE, SQLiteStore
from cortex.store import MissionRecord, get_store, reset_store
from schemas.agent import ARES_AGENT, parse_agent
from schemas.mission import SAMPLE_MISSION, MissionState, MissionStatus, parse_mission

EXAMPLES = Path(__file__).resolve().parents[2] / "schemas" / "examples"


def test_sqlite_roundtrip_survives_new_connection(tmp_path: Path) -> None:
    db = tmp_path / "roundtrip.db"
    first = SQLiteStore(db)
    first.put_agent(parse_agent(ARES_AGENT))
    first.put_mission(MissionRecord(mission=parse_mission(SAMPLE_MISSION)))
    first.close()

    second = SQLiteStore(db)
    agent = second.get_agent("ares")
    record = second.get_mission("qualify-inbound-lead")
    second.close()

    assert agent is not None
    assert agent.metadata.name == "ares"
    assert record is not None
    assert record.mission.metadata.name == "qualify-inbound-lead"
    assert record.mission.status.state == MissionState.DRAFT
    assert record.mission.spec.objective == parse_mission(SAMPLE_MISSION).spec.objective


def test_run_status_survives_new_connection() -> None:
    create_agent_from_mapping(ARES_AGENT)
    create_mission_from_mapping(SAMPLE_MISSION)
    ran = run_mission("qualify-inbound-lead")
    assert ran.mission.status.state == MissionState.VERIFYING

    reset_store()
    restored = mission_status("qualify-inbound-lead")

    assert restored.mission.status.state == MissionState.VERIFYING
    assert restored.last_result is not None
    assert restored.last_result.claimed_finished is True
    assert restored.completion is not None
    assert restored.completion.satisfied is False
    assert get_store().get_agent("ares") is not None


def test_interrupted_run_recovers_to_failed_not_completed(tmp_path: Path) -> None:
    db = tmp_path / "interrupted.db"
    first = SQLiteStore(db)
    mission = parse_mission(SAMPLE_MISSION).model_copy(
        update={"status": MissionStatus(state=MissionState.RUNNING)}
    )
    first.put_agent(parse_agent(ARES_AGENT))
    first.put_mission(MissionRecord(mission=mission))
    first.close()

    second = SQLiteStore(db)
    recovered = second.recover_interrupted_runs()
    record = second.get_mission("qualify-inbound-lead")
    second.close()

    assert recovered == ["qualify-inbound-lead"]
    assert record is not None
    assert record.mission.status.state == MissionState.FAILED
    assert record.mission.status.state != MissionState.COMPLETED
    assert record.recovery_note == INTERRUPTED_RECOVERY_NOTE


def test_cli_status_and_run_in_new_process_after_create(tmp_path: Path) -> None:
    db = tmp_path / "cli.db"
    env = os.environ.copy()
    env["CORTEX_DB"] = str(db)
    cwd = Path(__file__).resolve().parents[2]

    created_agent = _cli(env, cwd, ["agent", "create", str(EXAMPLES / "ares.agent.json")])
    assert created_agent.returncode == 0, created_agent.stderr
    created_mission = _cli(
        env,
        cwd,
        ["mission", "create", str(EXAMPLES / "qualify-inbound-lead.mission.json")],
    )
    assert created_mission.returncode == 0, created_mission.stderr

    status = _cli(env, cwd, ["mission", "status", "qualify-inbound-lead"])
    assert status.returncode == 0, status.stderr
    assert "qualify-inbound-lead: draft" in status.stdout

    ran = _cli(env, cwd, ["mission", "run", "qualify-inbound-lead"])
    assert ran.returncode == 0, ran.stderr
    assert "qualify-inbound-lead: verifying" in ran.stdout
    assert "claimed_finished: true" in ran.stdout

    after = _cli(env, cwd, ["mission", "status", "qualify-inbound-lead"])
    assert after.returncode == 0, after.stderr
    assert "qualify-inbound-lead: verifying" in after.stdout
    assert after.stdout.splitlines()[0] != "qualify-inbound-lead: completed"


def test_cli_reports_interrupted_run_recovery(tmp_path: Path) -> None:
    db = tmp_path / "recover.db"
    store = SQLiteStore(db)
    store.put_agent(parse_agent(ARES_AGENT))
    running = parse_mission(SAMPLE_MISSION).model_copy(
        update={"status": MissionStatus(state=MissionState.RUNNING)}
    )
    store.put_mission(MissionRecord(mission=running))
    store.close()

    env = os.environ.copy()
    env["CORTEX_DB"] = str(db)
    cwd = Path(__file__).resolve().parents[2]

    status = _cli(env, cwd, ["mission", "status", "qualify-inbound-lead"])
    combined = status.stdout + status.stderr
    assert status.returncode == 0, combined
    assert "qualify-inbound-lead: failed" in status.stdout
    assert "recovery:" in status.stdout
    assert "not completed" in status.stdout
    assert "completed" not in status.stdout.splitlines()[0]


def _cli(env: dict[str, str], cwd: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "cortex.cli", *args],
        cwd=cwd,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
