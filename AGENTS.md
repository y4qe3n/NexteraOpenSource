# AGENTS.md

Guidance for humans and coding agents working in this repository.

## What this repo is

Nextera Cortex v0.1. Modular monolith in Python. Project lives at the
repository root.

## Day 4 scope (current)

- Package skeleton under `cortex/`
- Pydantic Agent and Mission schemas (`apiVersion cortex.nextera/v1alpha1`)
- Deny-by-default security notes in `SECURITY.md`
- Typer CLI entry point `cortex`
- Commands: `agent create`, `mission create`, `mission run`, `mission status`,
  `doctor`
- Mock model adapter with deterministic structured output
- SQLite persistence under `cortex/storage` (local file, no server)
- Interrupted `running` missions recover to `failed` and say so
- Tool registry with safe local tools (`echo`, `write_workspace_file`)
- Deny-by-default policy: a tool runs only when the agent permissions and
  the mission policy both allow that exact tool
- Gateway checks policy before invocation; a denied tool has no side effect
- Schema, CLI, mock-run, persistence, and tool-policy tests under `tests/unit/`

## Do not do in this task / this week unless asked

- Days 5–7 of the week plan: approval workflow, audit export, install
  checklist
- Web dashboard
- Real model providers or paid APIs
- Unrestricted shell tools, network tools, or messaging tools
- Weakening deny-by-default permissions

## Stack

Python, Pydantic, Typer, PyYAML, Pytest, SQLite. FastAPI comes later.

## Tests

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

Schema tests must accept the canonical valid Agent (`ares`) and Mission, and
reject invalid documents. CLI tests cover create, mock run, status, and
doctor. A mock run must not mark the sample mission completed just because
the model claims it finished. Persistence tests open a new storage
connection and read the same mission back. A restart mid-run must not mark
a mission completed. Tool tests must show a permitted tool running and a
prohibited tool denied with no side effect.

## Security

Read `SECURITY.md` before changing schemas, permissions, or anything that
could execute tools or call a network.
