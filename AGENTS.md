# AGENTS.md

Guidance for humans and coding agents working in this repository.

## What this repo is

Nextera Cortex v0.1. Modular monolith in Python. Project lives at the
repository root.

## Studio scope (current)

- Package skeleton under `cortex/`
- Pydantic Agent and Mission schemas (`apiVersion cortex.nextera/v1alpha1`)
- Deny-by-default security notes in `SECURITY.md`
- Typer CLI entry point `cortex`
- Commands: `agent create`, `mission create`, `mission run`, `mission status`,
  `mission cancel`, `mission report`, `approval list`, `approval approve`,
  `approval reject`, `audit export`, `doctor`
- Mock model adapter with deterministic structured output
- SQLite persistence under `cortex/storage` (local file, no server)
- Interrupted `running` missions recover to `failed` and say so
- Tool registry with safe local tools (`echo`, `write_workspace_file`)
- Deny-by-default policy: a tool runs only when the agent permissions and
  the mission policy both allow that exact tool
- When mission `requiredApprovals` names that tool, policy returns review:
  the mission moves to `awaiting_approval` and the tool does not run
- Approvals are bound to the exact tool and parameters
- `maxSteps` and the R0 `budgetZAR` cap are enforced at runtime
- A finished mission produces a structured completion report: objective,
  status, criteria results, and artifact or evidence pointers
- A mission is completed only when every completion criterion passes
- Audit events record tool requests, policy decisions, approvals, denials,
  and execution results, including agent, mission, tool, decision, reason,
  and policy version. Model private reasoning is not stored
- `cortex audit export` writes a redacted history; secrets and raw
  credentials must not appear
- Local install and first-run steps in `README.md` that match the real CLI
- Checklist configuration files under `schemas/examples/`
- Recorded v0.1 checklist in `docs/v0.1-checklist.md`
- FastAPI operator API in `cortex/api` over the same SQLite store as the CLI
- Cortex Studio in `studio/` (Next.js, TypeScript, Tailwind)
- Schema, CLI, mock-run, persistence, tool-policy, approval, report, audit,
  security, and API tests under `tests/unit/`

## Do not do unless asked

- Real model providers or paid APIs
- Unrestricted shell tools, network tools, or messaging tools
- Weakening deny-by-default permissions
- New product features beyond v0.1 checklist gaps

## Stack

Python, Pydantic, Typer, PyYAML, Pytest, SQLite, FastAPI. Studio is Next.js,
React, TypeScript, and Tailwind.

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
prohibited tool denied with no side effect. Approval tests must cover
approve, reject, parameter mismatch, cancel, step limit, and R0 deny.
Security tests must show that an injected instruction cannot bypass an
approval gate, a denied tool has no side effect, and an approval cannot be
reused for different parameters. Example documents under `schemas/examples/`
must validate. API tests must use the real store: create, run, report,
approve or reject, cancel, and redacted audit.

## Security

Read `SECURITY.md` before changing schemas, permissions, or anything that
could execute tools or call a network.
