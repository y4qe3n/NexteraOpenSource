"""Agent and mission registry.

Day 3 persists created resources and mock-run results in a local SQLite file
so a mission survives a process restart. Day 4 also persists tool outcomes.
Day 5 persists parameter-bound approvals and in-run progress.
Day 6 persists audit events for redacted export.
MemoryStore remains available for isolated unit tests.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from cortex.approvals.models import Approval
from cortex.audit.models import AuditEvent
from cortex.models.base import ModelResult
from cortex.runtime.completion import CompletionCheck
from cortex.tools.base import ToolRequest, ToolResult
from schemas.agent import Agent
from schemas.mission import Mission

DEFAULT_DB_RELATIVE = Path(".cortex") / "cortex.db"


@dataclass
class MissionRecord:
    mission: Mission
    last_result: ModelResult | None = None
    completion: CompletionCheck | None = None
    recovery_note: str | None = None
    tool_outcomes: tuple[ToolResult, ...] = ()
    steps_used: int = 0
    spent_zar: float = 0.0
    pending_requests: tuple[ToolRequest, ...] = ()
    pending_approval_id: str | None = None
    limit_note: str | None = None


class Store(Protocol):
    """Persistence backend used by the CLI and mock runner."""

    def put_agent(self, agent: Agent) -> None: ...

    def get_agent(self, name: str) -> Agent | None: ...

    def list_agents(self) -> list[Agent]: ...

    def put_mission(self, record: MissionRecord) -> None: ...

    def get_mission(self, name: str) -> MissionRecord | None: ...

    def list_missions(self) -> list[MissionRecord]: ...

    def put_approval(self, approval: Approval) -> None: ...

    def get_approval(self, approval_id: str) -> Approval | None: ...

    def list_approvals(self, mission_name: str | None = None) -> list[Approval]: ...

    def append_audit_event(self, event: AuditEvent) -> None: ...

    def list_audit_events(self, mission_name: str | None = None) -> list[AuditEvent]: ...

    def close(self) -> None: ...


@dataclass
class MemoryStore:
    agents: dict[str, Agent] = field(default_factory=dict)
    missions: dict[str, MissionRecord] = field(default_factory=dict)
    approvals: dict[str, Approval] = field(default_factory=dict)
    audit_events: list[AuditEvent] = field(default_factory=list)

    def put_agent(self, agent: Agent) -> None:
        self.agents[agent.metadata.name] = agent

    def get_agent(self, name: str) -> Agent | None:
        return self.agents.get(name)

    def list_agents(self) -> list[Agent]:
        return [self.agents[name] for name in sorted(self.agents)]

    def put_mission(self, record: MissionRecord) -> None:
        self.missions[record.mission.metadata.name] = record

    def get_mission(self, name: str) -> MissionRecord | None:
        return self.missions.get(name)

    def list_missions(self) -> list[MissionRecord]:
        return [self.missions[name] for name in sorted(self.missions)]

    def put_approval(self, approval: Approval) -> None:
        self.approvals[approval.id] = approval

    def get_approval(self, approval_id: str) -> Approval | None:
        return self.approvals.get(approval_id)

    def list_approvals(self, mission_name: str | None = None) -> list[Approval]:
        items = list(self.approvals.values())
        if mission_name is not None:
            items = [item for item in items if item.mission_name == mission_name]
        return items

    def append_audit_event(self, event: AuditEvent) -> None:
        self.audit_events.append(event)

    def list_audit_events(self, mission_name: str | None = None) -> list[AuditEvent]:
        if mission_name is None:
            return list(self.audit_events)
        return [item for item in self.audit_events if item.mission == mission_name]

    def close(self) -> None:
        return None


_STORE: Store | None = None


def default_db_path() -> Path:
    """Return the SQLite file path.

    ``CORTEX_DB`` wins when set. Otherwise the file lives at
    ``.cortex/cortex.db`` under the current working directory.
    """
    override = os.environ.get("CORTEX_DB")
    if override:
        return Path(override)
    return Path.cwd() / DEFAULT_DB_RELATIVE


def get_store() -> Store:
    """Return the process store, opening SQLite and recovering interrupted runs."""
    global _STORE
    if _STORE is None:
        from cortex.storage.sqlite import SQLiteStore

        store = SQLiteStore(default_db_path())
        store.recover_interrupted_runs()
        _STORE = store
    return _STORE


def reset_store() -> None:
    """Close and drop the process store. Used by tests and CLI isolation."""
    global _STORE
    if _STORE is not None:
        _STORE.close()
    _STORE = None
