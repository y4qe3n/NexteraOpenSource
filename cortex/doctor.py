"""Local environment checks for the Cortex CLI."""

from __future__ import annotations

import sqlite3
import sys
from dataclasses import dataclass

from cortex.models.mock import MockModel
from cortex.tools.registry import FORBIDDEN_TOOL_NAMES, default_registry
from schemas.agent import ARES_AGENT, parse_agent
from schemas.mission import SAMPLE_MISSION, parse_mission


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def run_doctor() -> list[Check]:
    checks: list[Check] = []

    version = sys.version_info
    py_ok = version >= (3, 11)
    checks.append(
        Check(
            "python",
            py_ok,
            f"{version.major}.{version.minor}.{version.micro}",
        )
    )

    try:
        import pydantic

        checks.append(Check("pydantic", True, pydantic.__version__))
    except Exception as exc:  # pragma: no cover - import failure
        checks.append(Check("pydantic", False, str(exc)))

    try:
        import typer

        checks.append(Check("typer", True, typer.__version__))
    except Exception as exc:  # pragma: no cover
        checks.append(Check("typer", False, str(exc)))

    try:
        agent = parse_agent(ARES_AGENT)
        mission = parse_mission(SAMPLE_MISSION)
        checks.append(
            Check("schemas", True, f"agent={agent.metadata.name} mission={mission.metadata.name}")
        )
    except Exception as exc:
        checks.append(Check("schemas", False, str(exc)))
        return checks

    try:
        result = MockModel().complete(mission, agent)
        mock_ok = (
            result.model == "mock"
            and result.claimed_finished is True
            and bool(result.deliverables)
        )
        checks.append(
            Check(
                "mock-model",
                mock_ok,
                "deterministic local adapter; no network",
            )
        )
    except Exception as exc:
        checks.append(Check("mock-model", False, str(exc)))

    try:
        conn = sqlite3.connect(":memory:")
        conn.execute("SELECT 1")
        conn.close()
        checks.append(
            Check(
                "sqlite",
                True,
                f"{sqlite3.sqlite_version}; local file, no server",
            )
        )
    except Exception as exc:  # pragma: no cover
        checks.append(Check("sqlite", False, str(exc)))

    try:
        names = default_registry().names()
        tools_ok = names == ("echo", "write_workspace_file") and not (
            set(names) & FORBIDDEN_TOOL_NAMES
        )
        checks.append(
            Check(
                "tools",
                tools_ok,
                "echo, write_workspace_file; no shell or network",
            )
        )
    except Exception as exc:
        checks.append(Check("tools", False, str(exc)))

    checks.append(Check("paid-apis", True, "none; R0 additional spending"))
    return checks


def doctor_ok(checks: list[Check] | None = None) -> bool:
    items = checks if checks is not None else run_doctor()
    return all(item.ok for item in items)
