# AGENTS.md

Guidance for humans and coding agents working in this repository.

## What this repo is

Nextera Cortex v0.1. Modular monolith in Python. Project lives at the
repository root.

## Day 2 scope (current)

- Package skeleton under `cortex/`
- Pydantic Agent and Mission schemas (`apiVersion: cortex.nextera/v1alpha1`)
- Deny-by-default security notes in `SECURITY.md`
- Typer CLI entry point `cortex`
- Commands: `agent create`, `mission create`, `mission run`, `mission status`,
  `doctor`
- Mock model adapter with deterministic structured output
- In-memory mission run (no SQLite)
- Schema, CLI, and mock-run tests under `tests/unit/`

## Do not do in this task / this week unless asked

- Days 3–7 of the week plan: SQLite, tool registry, approval workflow, audit
  export, install checklist
- Web dashboard
- Real model providers or paid APIs
- Unrestricted shell tools
- Weakening deny-by-default permissions

## Stack

Python, Pydantic, Typer, PyYAML, Pytest. FastAPI and SQLite come later.

## Tests

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

Schema tests must accept the canonical valid Agent (`ares`) and Mission, and
reject invalid documents. CLI tests cover create, mock run, status, and
doctor. A mock run must not mark the sample mission completed just because
the model claims it finished.

## Security

Read `SECURITY.md` before changing schemas, permissions, or anything that
could execute tools or call a network.
