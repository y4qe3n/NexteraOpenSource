# AGENTS.md

Guidance for humans and coding agents working in this repository.

## What this repo is

Nextera Cortex v0.1 foundation. Modular monolith in Python. Project lives at
the repository root.

## Day 1 scope (current)

- Package skeleton under `cortex/`
- Pydantic Agent and Mission schemas (`apiVersion: cortex.nextera/v1alpha1`)
- Deny-by-default security notes in `SECURITY.md`
- Schema validation tests under `tests/unit/`

## Do not do in this task / this week unless asked

- Days 2–7 of the week plan: CLI, mock runtime, SQLite, tool registry,
  approval workflow, audit export, install checklist
- Web dashboard
- Real model providers or paid APIs
- Unrestricted shell tools
- Weakening deny-by-default permissions

## Stack

Python, Pydantic, Pytest. FastAPI, Typer, and SQLite come later.

## Tests

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

Schema tests must accept the canonical valid Agent (`ares`) and Mission, and
reject invalid documents.

## Security

Read `SECURITY.md` before changing schemas, permissions, or anything that
could execute tools or call a network.
