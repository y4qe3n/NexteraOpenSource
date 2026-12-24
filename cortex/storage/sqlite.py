"""Local SQLite persistence. One file, no server."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

from cortex.approvals.models import Approval, ApprovalStatus
from cortex.audit.models import AuditEvent, AuditEventType
from cortex.models.base import ModelResult
from cortex.runtime.completion import CompletionCheck, CriterionResult
from cortex.store import MissionRecord
from cortex.tools.base import ToolRequest, ToolResult
from schemas.agent import parse_agent
from schemas.mission import MissionState, MissionStatus, parse_mission

INTERRUPTED_RECOVERY_NOTE = (
    "recovered from interrupted run; marked failed (not completed)"
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS agents (
    name TEXT PRIMARY KEY,
    document TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS missions (
    name TEXT PRIMARY KEY,
    document TEXT NOT NULL,
    last_result TEXT,
    completion TEXT,
    recovery_note TEXT,
    tool_outcomes TEXT,
    steps_used INTEGER,
    spent_zar REAL,
    pending_requests TEXT,
    pending_approval_id TEXT,
    limit_note TEXT
);

CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    mission_name TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    arguments TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    status TEXT NOT NULL,
    reason TEXT
);

CREATE TABLE IF NOT EXISTS audit_events (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    agent TEXT NOT NULL,
    mission TEXT NOT NULL,
    tool TEXT NOT NULL,
    decision TEXT NOT NULL,
    reason TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    details TEXT
);
"""

_MISSION_COLUMNS = (
    "tool_outcomes",
    "steps_used",
    "spent_zar",
    "pending_requests",
    "pending_approval_id",
    "limit_note",
)


class SQLiteStore:
    """Persist agents, missions, approvals, audit events, and run status."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        if self.path.parent and str(self.path.parent) not in {"", "."}:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        # FastAPI runs sync handlers on a thread pool; one connection is shared.
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._ensure_mission_columns()
        self._conn.commit()

    def put_agent(self, agent) -> None:
        payload = json.dumps(agent.model_dump(mode="json", by_alias=True))
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO agents (name, document) VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET document = excluded.document
                """,
                (agent.metadata.name, payload),
            )
            self._conn.commit()

    def get_agent(self, name: str):
        with self._lock:
            row = self._conn.execute(
                "SELECT document FROM agents WHERE name = ?",
                (name,),
            ).fetchone()
        if row is None:
            return None
        return parse_agent(json.loads(row["document"]))

    def list_agents(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT document FROM agents ORDER BY name"
            ).fetchall()
        return [parse_agent(json.loads(row["document"])) for row in rows]

    def put_mission(self, record: MissionRecord) -> None:
        document = json.dumps(record.mission.model_dump(mode="json", by_alias=True))
        last_result = (
            json.dumps(_model_result_to_dict(record.last_result))
            if record.last_result is not None
            else None
        )
        completion = (
            json.dumps(_completion_to_dict(record.completion))
            if record.completion is not None
            else None
        )
        tool_outcomes = json.dumps([_tool_result_to_dict(item) for item in record.tool_outcomes])
        pending_requests = json.dumps(
            [_tool_request_to_dict(item) for item in record.pending_requests]
        )
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO missions (
                    name, document, last_result, completion, recovery_note, tool_outcomes,
                    steps_used, spent_zar, pending_requests, pending_approval_id, limit_note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    document = excluded.document,
                    last_result = excluded.last_result,
                    completion = excluded.completion,
                    recovery_note = excluded.recovery_note,
                    tool_outcomes = excluded.tool_outcomes,
                    steps_used = excluded.steps_used,
                    spent_zar = excluded.spent_zar,
                    pending_requests = excluded.pending_requests,
                    pending_approval_id = excluded.pending_approval_id,
                    limit_note = excluded.limit_note
                """,
                (
                    record.mission.metadata.name,
                    document,
                    last_result,
                    completion,
                    record.recovery_note,
                    tool_outcomes,
                    record.steps_used,
                    record.spent_zar,
                    pending_requests,
                    record.pending_approval_id,
                    record.limit_note,
                ),
            )
            self._conn.commit()

    def get_mission(self, name: str) -> MissionRecord | None:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT document, last_result, completion, recovery_note, tool_outcomes,
                       steps_used, spent_zar, pending_requests, pending_approval_id, limit_note
                FROM missions WHERE name = ?
                """,
                (name,),
            ).fetchone()
        if row is None:
            return None
        return _row_to_record(row)

    def list_missions(self) -> list[MissionRecord]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT document, last_result, completion, recovery_note, tool_outcomes,
                       steps_used, spent_zar, pending_requests, pending_approval_id, limit_note
                FROM missions ORDER BY name
                """
            ).fetchall()
        return [_row_to_record(row) for row in rows]

    def put_approval(self, approval: Approval) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO approvals (
                    id, mission_name, tool_name, arguments, fingerprint, status, reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    mission_name = excluded.mission_name,
                    tool_name = excluded.tool_name,
                    arguments = excluded.arguments,
                    fingerprint = excluded.fingerprint,
                    status = excluded.status,
                    reason = excluded.reason
                """,
                (
                    approval.id,
                    approval.mission_name,
                    approval.tool_name,
                    json.dumps(approval.arguments, sort_keys=True),
                    approval.fingerprint,
                    approval.status.value,
                    approval.reason,
                ),
            )
            self._conn.commit()

    def get_approval(self, approval_id: str) -> Approval | None:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT id, mission_name, tool_name, arguments, fingerprint, status, reason
                FROM approvals WHERE id = ?
                """,
                (approval_id,),
            ).fetchone()
        if row is None:
            return None
        return _row_to_approval(row)

    def list_approvals(self, mission_name: str | None = None) -> list[Approval]:
        with self._lock:
            if mission_name is None:
                rows = self._conn.execute(
                    """
                    SELECT id, mission_name, tool_name, arguments, fingerprint, status, reason
                    FROM approvals ORDER BY id
                    """
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT id, mission_name, tool_name, arguments, fingerprint, status, reason
                    FROM approvals WHERE mission_name = ? ORDER BY id
                    """,
                    (mission_name,),
                ).fetchall()
        return [_row_to_approval(row) for row in rows]

    def append_audit_event(self, event: AuditEvent) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO audit_events (
                    id, timestamp, event_type, agent, mission, tool, decision,
                    reason, policy_version, details
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.id,
                    event.timestamp,
                    event.event_type.value,
                    event.agent,
                    event.mission,
                    event.tool,
                    event.decision,
                    event.reason,
                    event.policy_version,
                    json.dumps(event.details, sort_keys=True, default=str),
                ),
            )
            self._conn.commit()

    def list_audit_events(self, mission_name: str | None = None) -> list[AuditEvent]:
        with self._lock:
            if mission_name is None:
                rows = self._conn.execute(
                    """
                    SELECT id, timestamp, event_type, agent, mission, tool, decision,
                           reason, policy_version, details
                    FROM audit_events ORDER BY timestamp, id
                    """
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT id, timestamp, event_type, agent, mission, tool, decision,
                           reason, policy_version, details
                    FROM audit_events WHERE mission = ? ORDER BY timestamp, id
                    """,
                    (mission_name,),
                ).fetchall()
        return [_row_to_audit_event(row) for row in rows]

    def recover_interrupted_runs(self) -> list[str]:
        """Move missions left in ``running`` to ``failed``. Never mark completed.

        A process that dies mid-run leaves ``running`` on disk. The next open
        recovers those missions to a safe failed state and records why.
        Waiting ``awaiting_approval`` missions stay waiting.
        """
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT document, last_result, completion, recovery_note, tool_outcomes,
                       steps_used, spent_zar, pending_requests, pending_approval_id, limit_note
                FROM missions
                """
            ).fetchall()
            recovered: list[str] = []
            for row in rows:
                record = _row_to_record(row)
                if record.mission.status.state != MissionState.RUNNING:
                    continue
                failed = record.mission.model_copy(
                    update={"status": MissionStatus(state=MissionState.FAILED)}
                )
                updated = MissionRecord(
                    mission=failed,
                    last_result=record.last_result,
                    completion=record.completion,
                    recovery_note=INTERRUPTED_RECOVERY_NOTE,
                    tool_outcomes=record.tool_outcomes,
                    steps_used=record.steps_used,
                    spent_zar=record.spent_zar,
                    pending_requests=record.pending_requests,
                    pending_approval_id=record.pending_approval_id,
                    limit_note=record.limit_note,
                )
                self.put_mission(updated)
                recovered.append(failed.metadata.name)
            return recovered

    def _ensure_mission_columns(self) -> None:
        columns = {
            row[1] for row in self._conn.execute("PRAGMA table_info(missions)").fetchall()
        }
        alterations = {
            "tool_outcomes": "ALTER TABLE missions ADD COLUMN tool_outcomes TEXT",
            "steps_used": "ALTER TABLE missions ADD COLUMN steps_used INTEGER",
            "spent_zar": "ALTER TABLE missions ADD COLUMN spent_zar REAL",
            "pending_requests": "ALTER TABLE missions ADD COLUMN pending_requests TEXT",
            "pending_approval_id": "ALTER TABLE missions ADD COLUMN pending_approval_id TEXT",
            "limit_note": "ALTER TABLE missions ADD COLUMN limit_note TEXT",
        }
        for name in _MISSION_COLUMNS:
            if name not in columns:
                self._conn.execute(alterations[name])

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def _row_to_record(row: sqlite3.Row) -> MissionRecord:
    mission = parse_mission(json.loads(row["document"]))
    last_result = (
        _model_result_from_dict(json.loads(row["last_result"]))
        if row["last_result"]
        else None
    )
    completion = (
        _completion_from_dict(json.loads(row["completion"]))
        if row["completion"]
        else None
    )
    raw_outcomes = row["tool_outcomes"] if "tool_outcomes" in row.keys() else None
    tool_outcomes: tuple[ToolResult, ...] = ()
    if raw_outcomes:
        parsed = json.loads(raw_outcomes)
        if isinstance(parsed, list):
            tool_outcomes = tuple(
                _tool_result_from_dict(item) for item in parsed if isinstance(item, dict)
            )
    pending_requests: tuple[ToolRequest, ...] = ()
    raw_pending = row["pending_requests"] if "pending_requests" in row.keys() else None
    if raw_pending:
        pending_requests = _tool_requests_from_list(json.loads(raw_pending))
    steps_used = 0
    if "steps_used" in row.keys() and row["steps_used"] is not None:
        steps_used = int(row["steps_used"])
    spent_zar = 0.0
    if "spent_zar" in row.keys() and row["spent_zar"] is not None:
        spent_zar = float(row["spent_zar"])
    pending_approval_id = None
    if "pending_approval_id" in row.keys():
        pending_approval_id = row["pending_approval_id"]
    limit_note = None
    if "limit_note" in row.keys():
        limit_note = row["limit_note"]
    return MissionRecord(
        mission=mission,
        last_result=last_result,
        completion=completion,
        recovery_note=row["recovery_note"],
        tool_outcomes=tool_outcomes,
        steps_used=steps_used,
        spent_zar=spent_zar,
        pending_requests=pending_requests,
        pending_approval_id=pending_approval_id,
        limit_note=limit_note,
    )


def _row_to_approval(row: sqlite3.Row) -> Approval:
    arguments = json.loads(row["arguments"]) if row["arguments"] else {}
    if not isinstance(arguments, dict):
        arguments = {}
    return Approval(
        id=str(row["id"]),
        mission_name=str(row["mission_name"]),
        tool_name=str(row["tool_name"]),
        arguments=dict(arguments),
        fingerprint=str(row["fingerprint"]),
        status=ApprovalStatus(str(row["status"])),
        reason=row["reason"],
    )


def _model_result_to_dict(result: ModelResult) -> dict[str, Any]:
    return {
        "model": result.model,
        "claimed_finished": result.claimed_finished,
        "summary": result.summary,
        "deliverables": dict(result.deliverables),
        "tool_requests": [
            {"name": item.name, "arguments": dict(item.arguments)}
            for item in result.tool_requests
        ],
    }


def _model_result_from_dict(data: dict[str, Any]) -> ModelResult:
    deliverables = data.get("deliverables") or {}
    if not isinstance(deliverables, dict):
        deliverables = {}
    return ModelResult(
        model=str(data["model"]),
        claimed_finished=bool(data["claimed_finished"]),
        summary=str(data["summary"]),
        deliverables={str(key): str(value) for key, value in deliverables.items()},
        tool_requests=_tool_requests_from_list(data.get("tool_requests")),
    )


def _tool_request_to_dict(request: ToolRequest) -> dict[str, Any]:
    return {"name": request.name, "arguments": dict(request.arguments)}


def _tool_requests_from_list(raw: Any) -> tuple[ToolRequest, ...]:
    if not isinstance(raw, list):
        return ()
    requests: list[ToolRequest] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        arguments = item.get("arguments") or {}
        if not isinstance(arguments, dict):
            arguments = {}
        requests.append(
            ToolRequest(
                name=str(item.get("name") or ""),
                arguments=dict(arguments),
            )
        )
    return tuple(requests)


def _tool_result_to_dict(result: ToolResult) -> dict[str, Any]:
    return {
        "name": result.name,
        "allowed": result.allowed,
        "invoked": result.invoked,
        "reason": result.reason,
        "output": result.output,
        "review_required": result.review_required,
    }


def _tool_result_from_dict(data: dict[str, Any]) -> ToolResult:
    output = data.get("output")
    return ToolResult(
        name=str(data.get("name") or ""),
        allowed=bool(data.get("allowed")),
        invoked=bool(data.get("invoked")),
        reason=str(data.get("reason") or ""),
        output=None if output is None else str(output),
        review_required=bool(data.get("review_required")),
    )


def _completion_to_dict(check: CompletionCheck) -> dict[str, Any]:
    return {
        "satisfied": check.satisfied,
        "unmet": list(check.unmet),
        "criteria": [
            {"criterion": item.criterion, "passed": item.passed} for item in check.criteria
        ],
    }


def _completion_from_dict(data: dict[str, Any]) -> CompletionCheck:
    unmet = data.get("unmet") or []
    raw_criteria = data.get("criteria") or []
    criteria: list[CriterionResult] = []
    if isinstance(raw_criteria, list):
        for item in raw_criteria:
            if not isinstance(item, dict):
                continue
            criteria.append(
                CriterionResult(
                    criterion=str(item.get("criterion") or ""),
                    passed=bool(item.get("passed")),
                )
            )
    return CompletionCheck(
        satisfied=bool(data.get("satisfied")),
        unmet=tuple(str(item) for item in unmet),
        criteria=tuple(criteria),
    )


def _row_to_audit_event(row: sqlite3.Row) -> AuditEvent:
    details: dict[str, Any] = {}
    raw = row["details"]
    if raw:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            details = parsed
    return AuditEvent(
        id=str(row["id"]),
        timestamp=str(row["timestamp"]),
        event_type=AuditEventType(str(row["event_type"])),
        agent=str(row["agent"]),
        mission=str(row["mission"]),
        tool=str(row["tool"]),
        decision=str(row["decision"]),
        reason=str(row["reason"]),
        policy_version=str(row["policy_version"]),
        details=details,
    )
