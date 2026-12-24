"""Studio API over the real mock runtime and isolated SQLite store."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from cortex.api.app import app
from schemas.agent import ARES_AGENT
from schemas.mission import SAMPLE_MISSION

EXAMPLES = Path(__file__).resolve().parents[2] / "schemas" / "examples"
CLIENT = TestClient(app)


def _load(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def test_health_reports_mock_runtime_and_no_paid_apis() -> None:
    response = CLIENT.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["paidApis"] is False
    names = {item["name"] for item in body["checks"]}
    assert "mock-model" in names
    assert "paid-apis" in names


def test_overview_empty_store_has_zero_spend() -> None:
    response = CLIENT.get("/api/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["agentCount"] == 0
    assert body["missionCount"] == 0
    assert body["pendingApprovalCount"] == 0
    assert body["spendZAR"] == 0
    assert body["budgetZAR"] == 0
    assert body["paidApis"] is False


def test_create_list_and_show_agent() -> None:
    created = CLIENT.post("/api/agents", json=ARES_AGENT)
    assert created.status_code == 201, created.text
    assert created.json()["metadata"]["name"] == "ares"

    listed = CLIENT.get("/api/agents")
    assert listed.status_code == 200
    assert listed.json()["count"] == 1
    assert listed.json()["agents"][0]["spec"]["model"] == "mock"

    shown = CLIENT.get("/api/agents/ares")
    assert shown.status_code == 200
    assert shown.json()["spec"]["role"] == "Business development specialist"

    missing = CLIENT.get("/api/agents/missing")
    assert missing.status_code == 404


def test_duplicate_agent_is_conflict() -> None:
    assert CLIENT.post("/api/agents", json=ARES_AGENT).status_code == 201
    again = CLIENT.post("/api/agents", json=ARES_AGENT)
    assert again.status_code == 409


def test_invalid_agent_is_rejected() -> None:
    response = CLIENT.post("/api/agents", json={"kind": "Agent"})
    assert response.status_code == 422


def test_mission_run_status_and_report() -> None:
    assert CLIENT.post("/api/agents", json=_load("ares.agent.json")).status_code == 201
    created = CLIENT.post("/api/missions", json=_load("qualify-mock-note.mission.json"))
    assert created.status_code == 201, created.text
    assert created.json()["state"] == "draft"

    ran = CLIENT.post("/api/missions/qualify-mock-note/run")
    assert ran.status_code == 200, ran.text
    body = ran.json()
    assert body["state"] == "completed"
    assert body["lastResult"]["model"] == "mock"
    assert body["spentZAR"] == 0
    assert body["report"]["completed"] is True

    report = CLIENT.get("/api/missions/qualify-mock-note/report")
    assert report.status_code == 200
    assert report.json()["status"] == "completed"
    assert report.json()["completed"] is True

    overview = CLIENT.get("/api/overview").json()
    assert overview["spendZAR"] == 0
    assert overview["missionCounts"]["completed"] == 1


def test_sample_mission_stays_verifying_with_report() -> None:
    assert CLIENT.post("/api/agents", json=ARES_AGENT).status_code == 201
    assert CLIENT.post("/api/missions", json=SAMPLE_MISSION).status_code == 201
    ran = CLIENT.post("/api/missions/qualify-inbound-lead/run")
    assert ran.status_code == 200
    assert ran.json()["state"] == "verifying"
    assert ran.json()["lastResult"]["claimedFinished"] is True
    report = CLIENT.get("/api/missions/qualify-inbound-lead/report")
    assert report.status_code == 200
    assert report.json()["completed"] is False


def test_cancel_draft_mission() -> None:
    assert CLIENT.post("/api/agents", json=_load("ares.agent.json")).status_code == 201
    assert CLIENT.post("/api/missions", json=_load("qualify-mock-note.mission.json")).status_code == 201
    cancelled = CLIENT.post("/api/missions/qualify-mock-note/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["state"] == "cancelled"
    report = CLIENT.get("/api/missions/qualify-mock-note/report")
    assert report.status_code == 200
    assert report.json()["status"] == "cancelled"


def test_approval_approve_runs_bound_write() -> None:
    assert CLIENT.post("/api/agents", json=_load("ares-tools.agent.json")).status_code == 201
    assert CLIENT.post("/api/missions", json=_load("review-write.mission.json")).status_code == 201
    ran = CLIENT.post("/api/missions/review-write/run")
    assert ran.status_code == 200, ran.text
    assert ran.json()["state"] == "awaiting_approval"
    approval_id = ran.json()["pendingApprovalId"]
    assert approval_id

    pending = CLIENT.get("/api/approvals", params={"pending": True})
    assert pending.status_code == 200
    assert pending.json()["count"] == 1
    assert pending.json()["approvals"][0]["id"] == approval_id
    assert pending.json()["approvals"][0]["toolName"] == "write_workspace_file"

    approved = CLIENT.post(f"/api/approvals/{approval_id}/approve")
    assert approved.status_code == 200, approved.text
    assert approved.json()["state"] in {"completed", "verifying"}
    assert approved.json()["pendingApprovalId"] is None
    outcomes = approved.json()["toolOutcomes"]
    assert any(item["name"] == "write_workspace_file" and item["invoked"] for item in outcomes)

    listed = CLIENT.get("/api/approvals").json()["approvals"]
    assert listed[0]["status"] == "approved"


def test_approval_reject_does_not_execute() -> None:
    assert CLIENT.post("/api/agents", json=_load("ares-tools.agent.json")).status_code == 201
    assert CLIENT.post("/api/missions", json=_load("review-write.mission.json")).status_code == 201
    ran = CLIENT.post("/api/missions/review-write/run")
    approval_id = ran.json()["pendingApprovalId"]

    rejected = CLIENT.post(f"/api/approvals/{approval_id}/reject")
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["state"] == "failed"
    outcomes = rejected.json()["toolOutcomes"]
    assert outcomes
    assert outcomes[-1]["invoked"] is False
    assert "rejected" in outcomes[-1]["reason"]

    again = CLIENT.post(f"/api/approvals/{approval_id}/approve")
    assert again.status_code == 409


def test_audit_export_is_redacted() -> None:
    assert CLIENT.post("/api/agents", json=_load("ares-echo.agent.json")).status_code == 201
    assert CLIENT.post("/api/missions", json=_load("audit-echo.mission.json")).status_code == 201
    ran = CLIENT.post("/api/missions/audit-echo/run")
    assert ran.status_code == 200, ran.text

    exported = CLIENT.get("/api/audit", params={"mission": "audit-echo"})
    assert exported.status_code == 200
    body = exported.json()
    assert body["redacted"] is True
    assert body["eventCount"] >= 1
    blob = json.dumps(body)
    assert "sk-live-CORTEXSECRET99" not in blob
    assert "hunter2-raw-password" not in blob
    assert "[REDACTED]" in blob


def test_examples_and_bootstrap_use_shipped_files() -> None:
    listed = CLIENT.get("/api/examples")
    assert listed.status_code == 200
    assert "ares-tools.agent.json" in listed.json()["agents"]
    assert "review-write.mission.json" in listed.json()["missions"]

    created = CLIENT.post("/api/examples/ares-tools.agent.json")
    assert created.status_code == 201, created.text
    assert created.json()["kind"] == "Agent"

    boot = CLIENT.post("/api/bootstrap")
    assert boot.status_code == 200, boot.text
    body = boot.json()
    assert "ares-tools.agent.json" in body["skipped"]
    assert "review-write.mission.json" in body["created"]
    overview = CLIENT.get("/api/overview").json()
    assert overview["agentCount"] == 1
    assert overview["missionCount"] >= 3
    assert overview["spendZAR"] == 0


def test_run_missing_mission_is_404() -> None:
    response = CLIENT.post("/api/missions/no-such/run")
    assert response.status_code == 404
