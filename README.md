# Nextera Cortex

Local-first agent mission runtime. This repository currently holds the **v0.1
Day 2 CLI**: Day 1 schemas plus a Typer CLI and a mock model that runs one
mission with no API cost.

The web dashboard, real model providers, multi-agent teams, workflows, memory
runtime, vault, and integrations are out of this week's plan. SQLite
persistence is Day 3.

## Layout

```
cortex/           modular monolith packages
  agents/         agent identity (schema in schemas/)
  missions/       mission unit of work (schema in schemas/)
  runtime/        mock execution loop and completion check
  policies/       deny-by-default checks (Day 4+)
  approvals/      human approval (Day 5+)
  models/         mock model adapter; no paid APIs this week
  tools/          tool registry (Day 4+)
  skills/         named skills
  memory/         scoped memory (later)
  audit/          audit trail (Day 6+)
  storage/        persistence (Day 3+)
  cli.py          Typer entry point (`cortex`)
schemas/          Pydantic Agent and Mission resources
tests/unit/       schema, CLI, and mock-run tests
docs/             schema notes
```

## Schemas

Resources use `apiVersion: cortex.nextera/v1alpha1`.

- **Agent** — `metadata.name`; `spec.role`, `department`, `model`, `autonomy`,
  `skills`, `limits` (`maxSteps`, `maxRuntimeSeconds`, `budgetZAR`),
  `permissions`, `memory`.
- **Mission** — objective, assigned agents, inputs, expected deliverables,
  dependencies, deadline, budget, permission policy, required approvals, and
  completion criteria. States: `draft`, `queued`, `running`,
  `awaiting_approval`, `verifying`, `completed`, `failed`, `cancelled`.

An agent claiming it finished is not completion. Completion requires
acceptance criteria.

Canonical examples: `schemas.agent.ARES_AGENT` and
`schemas.mission.SAMPLE_MISSION`.

## CLI

```bash
python3 -m pip install -e ".[dev]"
cortex doctor
cortex agent create schemas/examples/ares.agent.json
cortex mission create schemas/examples/qualify-inbound-lead.mission.json
cortex mission run qualify-inbound-lead
cortex mission status qualify-inbound-lead
```

`cortex agent create` and `cortex mission create` accept JSON or YAML.
Day 2 keeps agents, missions, and mock-run results in process memory, so
those commands share state only inside one process. Persistence across
restart is Day 3.

The sample mission stays in `verifying` after a mock run: its criteria
require a workspace brief and human acceptance. A mission is marked
`completed` only when a deterministic check finds that the mock output
satisfies every completion criterion.

## Develop

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

## Security

See [SECURITY.md](SECURITY.md). Deny by default. R0 additional spending. No
paid APIs this week.
