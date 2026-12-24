"""Typer CLI. Entry point: ``cortex``."""

from __future__ import annotations

from pathlib import Path

import typer
from pydantic import ValidationError

from cortex.approvals.service import ApprovalError, list_approvals
from cortex.audit.export import export_audit
from cortex.doctor import doctor_ok, run_doctor
from cortex.documents import DocumentError, load_mapping
from cortex.runtime.report import build_completion_report
from cortex.runtime.runner import (
    MissionRunError,
    approve_approval,
    cancel_mission,
    create_agent_from_mapping,
    create_mission_from_mapping,
    mission_status,
    reject_approval,
    run_mission,
)
from cortex.store import MissionRecord, get_store

app = typer.Typer(
    name="cortex",
    help="Nextera Cortex — local mission runtime (Day 6: completion report and audit export).",
    no_args_is_help=True,
)
agent_app = typer.Typer(help="Create and inspect agents.", no_args_is_help=True)
mission_app = typer.Typer(help="Create, run, cancel, and inspect missions.", no_args_is_help=True)
approval_app = typer.Typer(help="List, approve, and reject pending actions.", no_args_is_help=True)
audit_app = typer.Typer(help="Export the redacted audit history.", no_args_is_help=True)
app.add_typer(agent_app, name="agent")
app.add_typer(mission_app, name="mission")
app.add_typer(approval_app, name="approval")
app.add_typer(audit_app, name="audit")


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


@mission_app.command("cancel")
def mission_cancel(name: str = typer.Argument(..., help="Mission name.")) -> None:
    """Stop a running or waiting mission."""
    try:
        record = cancel_mission(name)
    except MissionRunError as exc:
        _fail(str(exc))
    _print_status(record)


@mission_app.command("report")
def mission_report(name: str = typer.Argument(..., help="Mission name.")) -> None:
    """Print the structured completion report for a finished mission."""
    try:
        record = mission_status(name)
    except MissionRunError as exc:
        _fail(str(exc))
    report = build_completion_report(record)
    if report is None:
        _fail(
            f"mission {name} is {record.mission.status.state.value} and has no completion report"
        )
    _print_report(report)


@approval_app.command("list")
def approval_list() -> None:
    """List approval records."""
    items = list_approvals(get_store())
    if not items:
        typer.echo("no approvals")
        return
    for item in items:
        typer.echo(
            f"{item.id} {item.status.value} {item.mission_name} {item.tool_name}"
        )


@approval_app.command("approve")
def approval_approve(approval_id: str = typer.Argument(..., help="Approval id.")) -> None:
    """Approve one pending action bound to its exact tool and parameters."""
    try:
        record = approve_approval(approval_id)
    except (ApprovalError, MissionRunError) as exc:
        _fail(str(exc))
    _print_status(record)


@approval_app.command("reject")
def approval_reject(approval_id: str = typer.Argument(..., help="Approval id.")) -> None:
    """Reject one pending action. The tool is not invoked."""
    try:
        record = reject_approval(approval_id)
    except (ApprovalError, MissionRunError) as exc:
        _fail(str(exc))
    _print_status(record)


@audit_app.command("export")
def audit_export(
    mission: str | None = typer.Option(None, "--mission", help="Limit export to one mission."),
    output: Path | None = typer.Option(None, "--output", help="Write redacted JSON to this path."),
) -> None:
    """Write a redacted audit history. Secrets and raw credentials are omitted."""
    payload = export_audit(get_store(), mission_name=mission, output=output)
    if output is None:
        typer.echo(payload)
    else:
        typer.echo(f"wrote redacted audit export to {output}")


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
    if record.limit_note:
        typer.echo(f"limit: {record.limit_note}")
    if record.pending_approval_id:
        typer.echo(f"approval: {record.pending_approval_id} pending")
    if record.last_result is None:
        typer.echo("model: not run")
        if record.tool_outcomes:
            _print_tools(record)
        report = build_completion_report(record)
        if report is not None:
            _print_report(report)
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
        _print_tools(record)
    report = build_completion_report(record)
    if report is not None:
        _print_report(report)


def _print_report(report) -> None:
    typer.echo("report:")
    typer.echo(f"  objective: {report.objective}")
    typer.echo(f"  status: {report.status}")
    typer.echo(f"  completed: {str(report.completed).lower()}")
    typer.echo("  criteria:")
    for item in report.criteria:
        mark = "pass" if item.passed else "fail"
        typer.echo(f"    - {mark}: {item.criterion}")
    if report.artifacts:
        typer.echo("  artifacts: " + ", ".join(report.artifacts))
    else:
        typer.echo("  artifacts: none")


def _print_tools(record: MissionRecord) -> None:
    typer.echo("tools:")
    for outcome in record.tool_outcomes:
        if outcome.review_required:
            status = "review"
        elif outcome.allowed and outcome.invoked and outcome.reason == "allowed":
            status = "allowed"
        elif outcome.invoked:
            status = "failed"
        else:
            status = "denied"
        typer.echo(f"  {outcome.name or '<empty>'}: {status} ({outcome.reason})")


if __name__ == "__main__":
    app()
