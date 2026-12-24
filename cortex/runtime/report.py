"""Structured completion report for a finished mission.

A mission is completed only when every completion criterion passes. The
model claiming it finished is recorded as a self-report, not as completion.
"""

from __future__ import annotations

from dataclasses import dataclass

from cortex.runtime.completion import CriterionResult, evaluate_completion
from cortex.store import MissionRecord
from schemas.mission import MissionState

_FINISHED = {
    MissionState.VERIFYING,
    MissionState.COMPLETED,
    MissionState.FAILED,
    MissionState.CANCELLED,
}


@dataclass(frozen=True)
class CompletionReport:
    mission: str
    objective: str
    status: str
    completed: bool
    claimed_finished: bool
    criteria: tuple[CriterionResult, ...]
    artifacts: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "mission": self.mission,
            "objective": self.objective,
            "status": self.status,
            "completed": self.completed,
            "claimedFinished": self.claimed_finished,
            "criteria": [
                {"criterion": item.criterion, "passed": item.passed} for item in self.criteria
            ],
            "artifacts": list(self.artifacts),
        }


def mission_is_finished(record: MissionRecord) -> bool:
    return record.mission.status.state in _FINISHED


def build_completion_report(record: MissionRecord) -> CompletionReport | None:
    """Return a structured report when the mission has finished, else None."""
    if not mission_is_finished(record):
        return None

    mission = record.mission
    check = record.completion
    if check is None and record.last_result is not None:
        check = evaluate_completion(mission, record.last_result)

    criteria = check.criteria if check is not None and check.criteria else _criteria_from_unmet(
        mission.spec.completion_criteria,
        check.unmet if check is not None else tuple(mission.spec.completion_criteria),
    )
    criteria_passed = bool(check is not None and check.satisfied and all(item.passed for item in criteria))
    completed = mission.status.state == MissionState.COMPLETED and criteria_passed
    claimed = bool(record.last_result.claimed_finished) if record.last_result is not None else False

    return CompletionReport(
        mission=mission.metadata.name,
        objective=mission.spec.objective,
        status=mission.status.state.value,
        completed=completed,
        claimed_finished=claimed,
        criteria=tuple(criteria),
        artifacts=_artifact_pointers(record),
    )


def _criteria_from_unmet(
    criteria: list[str],
    unmet: tuple[str, ...],
) -> tuple[CriterionResult, ...]:
    unmet_set = set(unmet)
    return tuple(
        CriterionResult(criterion=item, passed=item not in unmet_set) for item in criteria
    )


def _artifact_pointers(record: MissionRecord) -> tuple[str, ...]:
    pointers: list[str] = []
    if record.last_result is not None:
        for name, text in record.last_result.deliverables.items():
            if isinstance(text, str) and text.strip():
                pointers.append(f"deliverable:{name}")
    for outcome in record.tool_outcomes:
        if not (outcome.allowed and outcome.invoked and outcome.reason == "allowed"):
            continue
        if outcome.name == "write_workspace_file" and outcome.output:
            pointers.append(f"workspace:{outcome.output}")
        elif outcome.name:
            pointers.append(f"tool:{outcome.name}")
    return tuple(dict.fromkeys(pointers))
