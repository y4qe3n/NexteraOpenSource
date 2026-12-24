"""In-memory agent and mission registry.

Day 2 keeps created resources and mock-run results in process memory.
Persistence across restart is Day 3.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from cortex.models.base import ModelResult
from cortex.runtime.completion import CompletionCheck
from schemas.agent import Agent
from schemas.mission import Mission


@dataclass
class MissionRecord:
    mission: Mission
    last_result: ModelResult | None = None
    completion: CompletionCheck | None = None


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


_STORE = MemoryStore()


def get_store() -> MemoryStore:
    return _STORE


def reset_store() -> None:
    """Replace the process store. Used by tests and CLI isolation."""
    global _STORE
    _STORE = MemoryStore()
