"""Run one mission against the mock model and persist the result."""

from __future__ import annotations

from cortex.models.mock import MOCK_MODEL_NAME, MockModel
from cortex.runtime.completion import evaluate_completion
from cortex.store import MissionRecord, Store, get_store
from cortex.tools.gateway import ToolGateway
from schemas.mission import MissionState, MissionStatus


class MissionRunError(ValueError):
    """Raised when a mission cannot be created or run."""


def create_agent_from_mapping(data: dict, store: Store | None = None):
    from schemas.agent import parse_agent

    store = store or get_store()
    agent = parse_agent(data)
    name = agent.metadata.name
    if store.get_agent(name) is not None:
        raise MissionRunError(f"agent already exists: {name}")
    store.put_agent(agent)
    return agent


def create_mission_from_mapping(data: dict, store: Store | None = None):
    from schemas.mission import parse_mission

    store = store or get_store()
    mission = parse_mission(data)
    name = mission.metadata.name
    if store.get_mission(name) is not None:
        raise MissionRunError(f"mission already exists: {name}")
    for agent_name in mission.spec.assigned_agents:
        if store.get_agent(agent_name) is None:
            raise MissionRunError(f"assigned agent is not created: {agent_name}")
    record = MissionRecord(mission=mission)
    store.put_mission(record)
    return record


def run_mission(name: str, store: Store | None = None) -> MissionRecord:
    """Execute the mock model once, then apply the completion check."""
    store = store or get_store()
    record = store.get_mission(name)
    if record is None:
        raise MissionRunError(f"mission not found: {name}")

    mission = record.mission
    state = mission.status.state
    if state not in {MissionState.DRAFT, MissionState.QUEUED}:
        detail = f"mission {name} is {state.value} and cannot be run"
        if record.recovery_note:
            detail = f"{detail}; {record.recovery_note}"
        raise MissionRunError(detail)

    agents = []
    for agent_name in mission.spec.assigned_agents:
        agent = store.get_agent(agent_name)
        if agent is None:
            raise MissionRunError(f"assigned agent is not created: {agent_name}")
        if agent.spec.model != MOCK_MODEL_NAME:
            raise MissionRunError(
                f"agent {agent_name} model is {agent.spec.model!r}; "
                "this runtime runs the mock model only"
            )
        agents.append(agent)

    running = mission.model_copy(update={"status": MissionStatus(state=MissionState.RUNNING)})
    store.put_mission(MissionRecord(mission=running))

    result = MockModel().complete(running, agents[0])
    gateway = ToolGateway()
    tool_outcomes = tuple(
        gateway.handle(request, agents[0], running) for request in result.tool_requests
    )
    check = evaluate_completion(running, result)

    # claimed_finished is ignored as authority. Completion requires the check.
    final_state = MissionState.COMPLETED if check.satisfied else MissionState.VERIFYING
    finished = running.model_copy(update={"status": MissionStatus(state=final_state)})
    updated = MissionRecord(
        mission=finished,
        last_result=result,
        completion=check,
        tool_outcomes=tool_outcomes,
    )
    store.put_mission(updated)
    return updated


def mission_status(name: str, store: Store | None = None) -> MissionRecord:
    store = store or get_store()
    record = store.get_mission(name)
    if record is None:
        raise MissionRunError(f"mission not found: {name}")
    return record
