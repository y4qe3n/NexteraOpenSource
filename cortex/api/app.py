"""FastAPI read/write surface for Cortex Studio.

Every handler uses the same store and runner as the CLI. There is no second
source of truth and no paid model provider.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from cortex.api.serialize import (
    ACTIVE_STATES,
    agent_to_dict,
    approval_to_dict,
    mission_summary,
    mission_to_dict,
)
from cortex.approvals.service import ApprovalError, get_approval, list_approvals
from cortex.audit.export import build_export
from cortex.doctor import doctor_ok, run_doctor
from cortex.documents import DocumentError, load_mapping
from cortex.runtime.report import build_completion_report
from cortex.runtime.runner import (
    MissionRunError,
    approve_approval,
    cancel_mission,
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    reject_approval,
    run_mission,
)
from cortex.store import default_db_path, get_store
from schemas.mission import MissionState

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "schemas" / "examples"

BOOTSTRAP_FILES = (
    "ares-tools.agent.json",
    "qualify-mock-note.mission.json",
    "echo-note.mission.json",
    "review-write.mission.json",
    "audit-echo.mission.json",
)

app = FastAPI(
    title="Nextera Cortex API",
    version="0.1.0",
    description="Local operator API over the Cortex mock runtime. R0 spend.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _not_found(message: str) -> HTTPException:
    return HTTPException(status_code=404, detail=message)


def _conflict(message: str) -> HTTPException:
    return HTTPException(status_code=409, detail=message)


def _bad_request(message: str) -> HTTPException:
    return HTTPException(status_code=400, detail=message)


def _raise_run_error(exc: MissionRunError) -> None:
    message = str(exc)
    if "not found" in message:
        raise _not_found(message) from exc
    if "already exists" in message:
        raise _conflict(message) from exc
    if "cannot be" in message:
        raise _conflict(message) from exc
    raise _bad_request(message) from exc


def _raise_approval_error(exc: ApprovalError) -> None:
    message = str(exc)
    if "not found" in message:
        raise _not_found(message) from exc
    raise _conflict(message) from exc


@app.get("/api/health")
def health() -> dict[str, Any]:
    checks = run_doctor()
    return {
        "ok": doctor_ok(checks),
        "store": str(default_db_path()),
        "paidApis": False,
        "checks": [
            {"name": item.name, "ok": item.ok, "detail": item.detail} for item in checks
        ],
    }


@app.get("/api/overview")
def overview() -> dict[str, Any]:
    store = get_store()
    agents = store.list_agents()
    missions = store.list_missions()
    approvals = list_approvals(store)
    pending = [item for item in approvals if item.status.value == "pending"]
    spent = sum(record.spent_zar for record in missions)
    active = [
        mission_summary(record)
        for record in missions
        if record.mission.status.state in ACTIVE_STATES
    ]
    counts: dict[str, int] = {state.value: 0 for state in MissionState}
    for record in missions:
        counts[record.mission.status.state.value] += 1
    return {
        "agents": [agent_to_dict(agent) for agent in agents],
        "agentCount": len(agents),
        "missions": [mission_summary(record) for record in missions],
        "missionCount": len(missions),
        "activeMissions": active,
        "activeMissionCount": len(active),
        "pendingApprovals": [approval_to_dict(item) for item in pending],
        "pendingApprovalCount": len(pending),
        "spendZAR": spent,
        "budgetZAR": 0,
        "missionCounts": counts,
        "paidApis": False,
    }


@app.get("/api/agents")
def agents_list() -> dict[str, Any]:
    items = [agent_to_dict(agent) for agent in get_store().list_agents()]
    return {"agents": items, "count": len(items)}


@app.get("/api/agents/{name}")
def agents_get(name: str) -> dict[str, Any]:
    agent = get_store().get_agent(name)
    if agent is None:
        raise _not_found(f"agent not found: {name}")
    return agent_to_dict(agent)


@app.post("/api/agents", status_code=201)
def agents_create(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        agent = create_agent_from_mapping(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return agent_to_dict(agent)


@app.get("/api/missions")
def missions_list() -> dict[str, Any]:
    items = [mission_summary(record) for record in get_store().list_missions()]
    return {"missions": items, "count": len(items)}


@app.get("/api/missions/{name}")
def missions_get(name: str) -> dict[str, Any]:
    try:
        record = mission_status(name)
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return mission_to_dict(record)


@app.post("/api/missions", status_code=201)
def missions_create(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        record = create_mission_from_mapping(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return mission_to_dict(record)


@app.post("/api/missions/{name}/run")
def missions_run(name: str) -> dict[str, Any]:
    try:
        record = run_mission(name)
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return mission_to_dict(record)


@app.post("/api/missions/{name}/cancel")
def missions_cancel(name: str) -> dict[str, Any]:
    try:
        record = cancel_mission(name)
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return mission_to_dict(record)


@app.get("/api/missions/{name}/report")
def missions_report(name: str) -> dict[str, Any]:
    try:
        record = mission_status(name)
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    report = build_completion_report(record)
    if report is None:
        raise _conflict(
            f"mission {name} is {record.mission.status.state.value} and has no completion report"
        )
    return report.to_dict()


@app.get("/api/approvals")
def approvals_list(
    pending: bool = Query(False, description="Return only pending approvals."),
    mission: str | None = Query(None, description="Limit to one mission."),
) -> dict[str, Any]:
    items = list_approvals(get_store(), mission_name=mission, pending_only=pending)
    return {
        "approvals": [approval_to_dict(item) for item in items],
        "count": len(items),
    }


@app.get("/api/approvals/{approval_id}")
def approvals_get(approval_id: str) -> dict[str, Any]:
    try:
        approval = get_approval(get_store(), approval_id)
    except ApprovalError as exc:
        _raise_approval_error(exc)
        raise
    return approval_to_dict(approval)


@app.post("/api/approvals/{approval_id}/approve")
def approvals_approve(approval_id: str) -> dict[str, Any]:
    try:
        record = approve_approval(approval_id)
    except ApprovalError as exc:
        _raise_approval_error(exc)
        raise
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return mission_to_dict(record)


@app.post("/api/approvals/{approval_id}/reject")
def approvals_reject(approval_id: str) -> dict[str, Any]:
    try:
        record = reject_approval(approval_id)
    except ApprovalError as exc:
        _raise_approval_error(exc)
        raise
    except MissionRunError as exc:
        _raise_run_error(exc)
        raise
    return mission_to_dict(record)


@app.get("/api/audit")
def audit_export(
    mission: str | None = Query(None, description="Limit export to one mission."),
) -> dict[str, Any]:
    return build_export(get_store(), mission_name=mission)


@app.get("/api/examples")
def examples_list() -> dict[str, Any]:
    agents = sorted(path.name for path in EXAMPLES_DIR.glob("*.agent.json"))
    missions = sorted(path.name for path in EXAMPLES_DIR.glob("*.mission.json"))
    return {"agents": agents, "missions": missions}


@app.post("/api/examples/{filename}", status_code=201)
def examples_create(filename: str) -> dict[str, Any]:
    if "/" in filename or "\\" in filename or filename.startswith("."):
        raise _bad_request("invalid example filename")
    path = EXAMPLES_DIR / filename
    if not path.is_file():
        raise _not_found(f"example not found: {filename}")
    try:
        data = load_mapping(path)
    except DocumentError as exc:
        raise _bad_request(str(exc)) from exc
    kind = data.get("kind")
    if kind == "Agent":
        return {"kind": "Agent", "resource": agents_create(data)}
    if kind == "Mission":
        return {"kind": "Mission", "resource": missions_create(data)}
    raise _bad_request(f"example {filename} is not an Agent or Mission")


@app.post("/api/bootstrap")
def bootstrap() -> dict[str, Any]:
    """Create shipped sample resources when they are not already stored."""
    created: list[str] = []
    skipped: list[str] = []
    store = get_store()
    for filename in BOOTSTRAP_FILES:
        path = EXAMPLES_DIR / filename
        data = load_mapping(path)
        kind = data.get("kind")
        name = (data.get("metadata") or {}).get("name")
        if kind == "Agent":
            if store.get_agent(name) is not None:
                skipped.append(filename)
                continue
            create_agent_from_mapping(data, store=store)
            created.append(filename)
            continue
        if kind == "Mission":
            if store.get_mission(name) is not None:
                skipped.append(filename)
                continue
            try:
                create_mission_from_mapping(data, store=store)
            except MissionRunError as exc:
                raise _bad_request(str(exc)) from exc
            created.append(filename)
    return {"created": created, "skipped": skipped, "overview": overview()}
