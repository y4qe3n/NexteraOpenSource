"""Deterministic completion check against mock output.

An agent claiming it finished is not completion. Day 2 marks a mission
completed only when every completion criterion is machine-checkable and
satisfied by the mock result. Human acceptance and workspace-file criteria
stay unmet, so those missions remain in verifying.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from cortex.models.base import ModelResult
from schemas.mission import Mission

_PRESENT = re.compile(
    r"^(?P<name>[a-z0-9-]+)\s+is present(?:\s+in the mock result)?\.?$",
    re.IGNORECASE,
)
_CONTAINS = re.compile(
    r"^(?P<name>[a-z0-9-]+)\s+contains(?:\s+the word)?\s+(?P<phrase>.+?)\.?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class CriterionResult:
    criterion: str
    passed: bool


@dataclass(frozen=True)
class CompletionCheck:
    satisfied: bool
    unmet: tuple[str, ...]
    criteria: tuple[CriterionResult, ...] = ()


def evaluate_completion(mission: Mission, result: ModelResult) -> CompletionCheck:
    """Return whether mock output independently meets completion criteria."""
    unmet: list[str] = []
    criteria: list[CriterionResult] = []
    deliverables = {
        name: text
        for name, text in result.deliverables.items()
        if isinstance(text, str) and text.strip()
    }

    for name in mission.spec.expected_deliverables:
        if name not in deliverables:
            unmet.append(f"expected deliverable missing: {name}")

    combined = "\n".join(deliverables.values()).lower()

    for criterion in mission.spec.completion_criteria:
        passed = _criterion_met(criterion, deliverables, combined)
        criteria.append(CriterionResult(criterion=criterion, passed=passed))
        if not passed:
            unmet.append(criterion)

    # Deduplicate while preserving order.
    unique = tuple(dict.fromkeys(unmet))
    return CompletionCheck(
        satisfied=not unique,
        unmet=unique,
        criteria=tuple(criteria),
    )


def _criterion_met(
    criterion: str,
    deliverables: dict[str, str],
    combined: str,
) -> bool:
    text = criterion.strip()
    lowered = text.lower()

    # Fail closed: human gates and workspace files are later days.
    if "human" in lowered:
        return False
    if "workspace" in lowered:
        return False

    present = _PRESENT.match(text)
    if present:
        return present.group("name") in deliverables

    contains = _CONTAINS.match(text)
    if contains:
        body = deliverables.get(contains.group("name"), "")
        phrase = contains.group("phrase").strip().strip("\"'").lower()
        return bool(phrase) and phrase in body.lower()

    required_phrases = _content_phrases(lowered)
    if required_phrases:
        return all(phrase in combined for phrase in required_phrases)

    if "brief" in lowered and ("exist" in lowered or "present" in lowered):
        return any("brief" in name or "brief" in body.lower() for name, body in deliverables.items())

    return False


def _content_phrases(lowered: str) -> list[str]:
    phrases: list[str] = []
    if "fit" in lowered:
        phrases.append("fit")
    if "risk" in lowered:
        phrases.append("risk")
    if "next step" in lowered:
        phrases.append("next step")
    return phrases
