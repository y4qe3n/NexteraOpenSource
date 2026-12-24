"""Local SQLite persistence. One file, no server."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from cortex.models.base import ModelResult
from cortex.runtime.completion import CompletionCheck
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
    tool_outcomes TEXT
);
"""


class SQLiteStore:
    """Persist agents, missions, and run status in a local SQLite file."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        if self.path.parent and str(self.path.parent) not in {"", "."}:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._ensure_tool_outcomes_column()
        self._conn.commit()

    def put_agent(self, agent) -> None:
        payload = json.dumps(agent.model_dump(mode="json", by_alias=True))
        self._conn.execute(
            """
            INSERT INTO agents (name, document) VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET document = excluded.document
            """,
            (agent.metadata.name, payload),
        )
        self._conn.commit()

    def get_agent(self, name: str):
        row = self._conn.execute(
            "SELECT document FROM agents WHERE name = ?",
            (name,),
        ).fetchone()
        if row is None:
            return None
        return parse_agent(json.loads(row["document"]))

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
        self._conn.execute(
            """
            INSERT INTO missions (
                name, document, last_result, completion, recovery_note, tool_outcomes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                document = excluded.document,
                last_result = excluded.last_result,
                completion = excluded.completion,
                recovery_note = excluded.recovery_note,
                tool_outcomes = excluded.tool_outcomes
            """,
            (
                record.mission.metadata.name,
                document,
                last_result,
                completion,
                record.recovery_note,
                tool_outcomes,
            ),
        )
        self._conn.commit()

    def get_mission(self, name: str) -> MissionRecord | None:
        row = self._conn.execute(
            """
            SELECT document, last_result, completion, recovery_note, tool_outcomes
            FROM missions WHERE name = ?
            """,
            (name,),
        ).fetchone()
        if row is None:
            return None
        return _row_to_record(row)

    def recover_interrupted_runs(self) -> list[str]:
        """Move missions left in ``running`` to ``failed``. Never mark completed.

        A process that dies mid-run leaves ``running`` on disk. The next open
        recovers those missions to a safe failed state and records why.
        """
        rows = self._conn.execute(
            """
            SELECT name, document, last_result, completion, recovery_note, tool_outcomes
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
            )
            self.put_mission(updated)
            recovered.append(failed.metadata.name)
        return recovered

    def _ensure_tool_outcomes_column(self) -> None:
        columns = {
            row[1] for row in self._conn.execute("PRAGMA table_info(missions)").fetchall()
        }
        if "tool_outcomes" not in columns:
            self._conn.execute("ALTER TABLE missions ADD COLUMN tool_outcomes TEXT")

    def close(self) -> None:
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
            tool_outcomes = tuple(_tool_result_from_dict(item) for item in parsed if isinstance(item, dict))
    return MissionRecord(
        mission=mission,
        last_result=last_result,
        completion=completion,
        recovery_note=row["recovery_note"],
        tool_outcomes=tool_outcomes,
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
    }


def _tool_result_from_dict(data: dict[str, Any]) -> ToolResult:
    output = data.get("output")
    return ToolResult(
        name=str(data.get("name") or ""),
        allowed=bool(data.get("allowed")),
        invoked=bool(data.get("invoked")),
        reason=str(data.get("reason") or ""),
        output=None if output is None else str(output),
    )


def _completion_to_dict(check: CompletionCheck) -> dict[str, Any]:
    return {"satisfied": check.satisfied, "unmet": list(check.unmet)}


def _completion_from_dict(data: dict[str, Any]) -> CompletionCheck:
    unmet = data.get("unmet") or []
    return CompletionCheck(
        satisfied=bool(data.get("satisfied")),
        unmet=tuple(str(item) for item in unmet),
    )
