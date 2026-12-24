# Nextera Cortex

Local-first agent mission runtime. This repository currently holds the **v0.1
Day 3 runtime**: Day 1 schemas, a Typer CLI, a mock model, and SQLite
persistence so a mission survives a process restart.

The web dashboard, real model providers, multi-agent teams, workflows, memory
runtime, vault, and integrations are out of this week's plan. Tools,
approvals, and audit export come later in the week.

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
  storage/        SQLite persistence (local file, no server)
  cli.py          Typer entry point (`cortex`)
schemas/          Pydantic Agent and Mission resources
tests/unit/       schema, CLI, mock-run, and persistence tests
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
Agents, missions, and mock-run results are stored in a local SQLite file
(`.cortex/cortex.db` under the current directory, or `CORTEX_DB` if set).
`cortex mission status` and `cortex mission run` work in a new process after
create.

If a process stops while a mission is `running`, the next open recovers that
mission to `failed` and says so. Recovery never marks the mission completed.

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
