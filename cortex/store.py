"""Agent and mission registry.

Day 3 persists created resources and mock-run results in a local SQLite file
so a mission survives a process restart. Day 4 also persists tool outcomes.
MemoryStore remains available for isolated unit tests.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from cortex.models.base import ModelResult
from cortex.runtime.completion import CompletionCheck
from cortex.tools.base import ToolResult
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


class Store(Protocol):
    """Persistence backend used by the CLI and mock runner."""

    def put_agent(self, agent: Agent) -> None: ...

    def get_agent(self, name: str) -> Agent | None: ...

    def put_mission(self, record: MissionRecord) -> None: ...

    def get_mission(self, name: str) -> MissionRecord | None: ...

    def close(self) -> None: ...


@dataclass
class MemoryStore:
    agents: dict[str, Agent] = field(default_factory=dict)
    missions: dict[str, MissionRecord] = field(default_factory=dict)

    def put_agent(self, agent: Agent) -> None:
        self.agents[agent.metadata.name] = agent

    def get_agent(self, name: str) -> Agent | None:
        return self.agents.get(name)

    def put_mission(self, record: MissionRecord) -> None:
        self.missions[record.mission.metadata.name] = record

    def get_mission(self, name: str) -> MissionRecord | None:
        return self.missions.get(name)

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
