# Nextera Cortex

Local-first agent mission runtime. This repository currently holds the **v0.1
Day 1 foundation**: package skeleton, Agent and Mission schemas, and
deny-by-default security notes.

The web dashboard, real model providers, multi-agent teams, workflows, memory
runtime, vault, and integrations are out of this week's plan.

## Layout

```
cortex/           modular monolith packages
  agents/         agent identity (schema in schemas/)
  missions/       mission unit of work (schema in schemas/)
  runtime/        execution loop (Day 2+)
  policies/       deny-by-default checks (Day 4+)
  approvals/      human approval (Day 5+)
  models/         model providers; mock later; no paid APIs this week
  tools/          tool registry (Day 4+)
  skills/         named skills
  memory/         scoped memory (later)
  audit/          audit trail (Day 6+)
  storage/        persistence (Day 3+)
schemas/          Pydantic Agent and Mission resources
tests/unit/       schema validation tests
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

## Develop

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

## Security

See [SECURITY.md](SECURITY.md). Deny by default. R0 additional spending. No
paid APIs this week.
