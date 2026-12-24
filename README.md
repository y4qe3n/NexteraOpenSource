# Nextera Cortex

Local-first agent mission runtime. This repository currently holds the **v0.1
Day 6 runtime**: Day 1 schemas, a Typer CLI, a mock model, SQLite
persistence, a tool registry, deny-by-default policy, parameter-bound human
approval, cancel, step limits, R0 budget enforcement, a structured
completion report, and redacted audit export.

The web dashboard, real model providers, multi-agent teams, workflows, memory
runtime, vault, and integrations are out of this week's plan. Install docs
and the full v0.1 checklist pass come on Day 7.

## Layout

```
cortex/           modular monolith packages
  agents/         agent identity (schema in schemas/)
  missions/       mission unit of work (schema in schemas/)
  runtime/        mock execution loop and completion check
  policies/       deny-by-default tool policy, including review
  approvals/      human approval bound to exact tool and parameters
  models/         mock model adapter; no paid APIs this week
  tools/          tool registry and gateway
  skills/         named skills
  memory/         scoped memory (later)
  audit/          audit trail and redacted export
  storage/        SQLite persistence (local file, no server)
  cli.py          Typer entry point (`cortex`)
schemas/          Pydantic Agent and Mission resources
tests/unit/       schema, CLI, mock-run, persistence, tool, approval, report,
                  audit, and security tests
docs/             schema notes
```

## Schemas

Resources use `apiVersion: cortex.nextera/v1alpha1`.

- **Agent** — `metadata.name`; `spec.role`, `department`, `model`, `autonomy`,
  `skills`, `limits` (`maxSteps`, `maxRuntimeSeconds`, `budgetZAR`),
  `permissions` (including `allowedTools`), `memory`.
- **Mission** — objective, assigned agents, inputs, expected deliverables,
  dependencies, deadline, budget, permission policy, required approvals, and
  completion criteria. States: `draft`, `queued`, `running`,
  `awaiting_approval`, `verifying`, `completed`, `failed`, `cancelled`.

An agent claiming it finished is not completion. Completion requires
acceptance criteria.

Canonical examples: `schemas.agent.ARES_AGENT` and
`schemas.mission.SAMPLE_MISSION`.

## Tools and policy

The default registry ships two local tools: `echo` and `write_workspace_file`.
There is no shell, network, or messaging tool.

A tool runs only when all of the following are true:

- the tool is registered
- the agent `permissions.allowedTools` lists that exact name
- the mission `permissionPolicy.allowedTools` lists that exact name
- both sides grant the capability the tool needs (`write_workspace_file`
  needs `filesystem: workspace-only`)
- the action would not spend money (`budgetZAR` is 0 this week)

If those checks pass and `requiredApprovals` names that tool, policy returns
review. The mission moves to `awaiting_approval` and the tool does not run.
Otherwise the gateway denies the request and does not invoke the tool.
`allowedTools` defaults to empty.

The mock model copies optional `inputs.toolRequests` into the run. Those
requests are untrusted. Denials are stored with the mission.

Workspace files go under `.cortex/workspace` (or `CORTEX_WORKSPACE` if set).

Each mock model call and each tool request counts as one step. When
`maxSteps` is reached, remaining actions are not run.

## CLI

```bash
python3 -m pip install -e ".[dev]"
cortex doctor
cortex agent create schemas/examples/ares.agent.json
cortex mission create schemas/examples/qualify-inbound-lead.mission.json
cortex mission run qualify-inbound-lead
cortex mission status qualify-inbound-lead
cortex approval list
cortex approval approve <id>
cortex approval reject <id>
cortex mission cancel qualify-inbound-lead
cortex mission report qualify-inbound-lead
cortex audit export
```

`cortex agent create` and `cortex mission create` accept JSON or YAML.
Agents, missions, mock-run results, tool outcomes, and approvals are stored
in a local SQLite file (`.cortex/cortex.db` under the current directory, or
`CORTEX_DB` if set). `cortex mission status` and `cortex mission run` work
in a new process after create.

An approval is bound to the exact tool and parameters. Approving runs that
action only if the pending request still matches. Reject leaves the action
unexecuted. `cortex mission cancel` stops a running or waiting mission.

If a process stops while a mission is `running`, the next open recovers that
mission to `failed` and says so. Recovery never marks the mission completed.
A mission waiting in `awaiting_approval` stays waiting.

The sample mission stays in `verifying` after a mock run: its criteria
require a workspace brief and human acceptance. A mission is marked
`completed` only when a deterministic check finds that the mock output
satisfies every completion criterion. A finished mission produces a
structured completion report with the objective, status, criteria results,
and artifact or evidence pointers. `cortex mission report <name>` prints
that report.

Runtime records audit events for tool requests, policy decisions, approvals,
denials, and execution results. Each event includes agent, mission, tool,
decision, reason, and policy version. Model private reasoning is not stored.
`cortex audit export` writes a redacted history; secrets and raw credentials
are replaced before the export is written.

## Develop

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

## Security

See [SECURITY.md](SECURITY.md). Deny by default. R0 additional spending. No
paid APIs this week.
