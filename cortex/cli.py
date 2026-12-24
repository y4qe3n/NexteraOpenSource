"""Typer CLI. Entry point: ``cortex``."""

from __future__ import annotations

from pathlib import Path

import typer
from pydantic import ValidationError

from cortex.doctor import doctor_ok, run_doctor
from cortex.documents import DocumentError, load_mapping
from cortex.runtime.runner import (
    MissionRunError,
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    run_mission,
)
from cortex.store import MissionRecord

app = typer.Typer(
    name="cortex",
    help="Nextera Cortex — local mission runtime (Day 4: tool registry and deny policy).",
    no_args_is_help=True,
)
agent_app = typer.Typer(help="Create and inspect agents.", no_args_is_help=True)
mission_app = typer.Typer(help="Create, run, and inspect missions.", no_args_is_help=True)
app.add_typer(agent_app, name="agent")
app.add_typer(mission_app, name="mission")


def _fail(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(code=1)


def _load(path: Path) -> dict:
    try:
        return load_mapping(path)
    except DocumentError as exc:
        _fail(str(exc))
        raise  # pragma: no cover


@agent_app.command("create")
def agent_create(
    file: Path = typer.Argument(..., exists=False, readable=True, help="JSON or YAML Agent file."),
) -> None:
    """Create an agent from a JSON or YAML file."""
    data = _load(file)
    try:
        agent = create_agent_from_mapping(data)
    except ValidationError as exc:
        _fail(f"invalid agent: {exc}")
    except MissionRunError as exc:
        _fail(str(exc))
    typer.echo(f"created agent {agent.metadata.name}")


@mission_app.command("create")
def mission_create(
    file: Path = typer.Argument(..., exists=False, readable=True, help="JSON or YAML Mission file."),
) -> None:
    """Create a mission from a JSON or YAML file."""
    data = _load(file)
    try:
        record = create_mission_from_mapping(data)
    except ValidationError as exc:
        _fail(f"invalid mission: {exc}")
    except MissionRunError as exc:
        _fail(str(exc))
    typer.echo(
        f"created mission {record.mission.metadata.name} "
        f"({record.mission.status.state.value})"
    )


@mission_app.command("run")
def mission_run(name: str = typer.Argument(..., help="Mission name.")) -> None:
    """Run a mission once with the mock model."""
    try:
        record = run_mission(name)
    except MissionRunError as exc:
        _fail(str(exc))
    _print_status(record)


@mission_app.command("status")
def mission_status_cmd(name: str = typer.Argument(..., help="Mission name.")) -> None:
    """Print the persisted status of a mission."""
    try:
        record = mission_status(name)
    except MissionRunError as exc:
        _fail(str(exc))
    _print_status(record)


@app.command("doctor")
def doctor() -> None:
    """Check that the local runtime can persist and run a mock mission."""
    checks = run_doctor()
    for item in checks:
        mark = "ok" if item.ok else "FAIL"
        typer.echo(f"{item.name}: {mark} ({item.detail})")
    if not doctor_ok(checks):
        raise typer.Exit(code=1)


def _print_status(record: MissionRecord) -> None:
    mission = record.mission
    typer.echo(f"{mission.metadata.name}: {mission.status.state.value}")
    typer.echo(f"objective: {mission.spec.objective}")
    if record.recovery_note:
        typer.echo(f"recovery: {record.recovery_note}")
    if record.last_result is None:
        typer.echo("model: not run")
        return
    result = record.last_result
    typer.echo(f"model: {result.model}")
    typer.echo(f"claimed_finished: {str(result.claimed_finished).lower()}")
    typer.echo(f"summary: {result.summary}")
    if result.deliverables:
        typer.echo("deliverables: " + ", ".join(result.deliverables))
    if record.completion is not None:
        if record.completion.satisfied:
            typer.echo("completion: criteria satisfied")
        else:
            typer.echo("completion: unmet")
            for item in record.completion.unmet:
                typer.echo(f"  - {item}")
    if record.tool_outcomes:
        typer.echo("tools:")
        for outcome in record.tool_outcomes:
            if outcome.allowed and outcome.invoked and outcome.reason == "allowed":
                status = "allowed"
            elif outcome.invoked:
                status = "failed"
            else:
                status = "denied"
            typer.echo(f"  {outcome.name or '<empty>'}: {status} ({outcome.reason})")


if __name__ == "__main__":
    app()
