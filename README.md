# Nextera Cortex

Local-first agent mission runtime. v0.1 runs structured missions with a mock
model, deny-by-default tools, human approval, cancel, step limits, an R0
budget, a completion report, and a redacted audit export.

Cortex Studio is the local operator console for this runtime. Real model
providers, multi-agent teams, workflows, memory runtime, vault, and
integrations are still out of scope. This build spends R0: no paid APIs and
no provider keys.

## Install

Requirements:

- Python 3.11 or newer
- `pip` and the standard-library `venv` module
- Git

On Debian or Ubuntu, install the venv package if `python3 -m venv` fails:

```bash
sudo apt-get install python3-venv
```

Clone the repository, create a virtual environment, and install Cortex:

```bash
git clone https://github.com/y4qe3n/NexteraOpenSource.git
cd NexteraOpenSource
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]"
cortex doctor
```

`cortex doctor` should print `ok` for Python, Pydantic, Typer, schemas, the
mock model, SQLite, tools, and paid APIs. The mock adapter is local. Do not
set provider API keys.

Studio also needs Node.js 20 or newer. From `studio/`:

```bash
npm install
```

Windows PowerShell uses `.venv\Scripts\Activate.ps1` instead of `source`.

## First run

From the repository root, with the virtual environment active:

```bash
cortex agent create schemas/examples/ares.agent.json
cortex mission create schemas/examples/qualify-inbound-lead.mission.json
cortex mission run qualify-inbound-lead
cortex mission status qualify-inbound-lead
cortex mission report qualify-inbound-lead
```

The sample agent uses `model: mock`. The sample mission stays in `verifying`
after the run: the mock claims it finished, and the completion check still
requires a workspace brief and human acceptance. `cortex mission report`
prints the structured report for that result.

A mission whose criteria are machine-checkable can complete:

```bash
cortex agent create schemas/examples/ares.agent.json
cortex mission create schemas/examples/qualify-mock-note.mission.json
cortex mission run qualify-mock-note
cortex mission report qualify-mock-note
```

Use a fresh working directory, or delete `.cortex/`, before creating the same
agent or mission name again. Agents and missions persist in
`.cortex/cortex.db` (or `CORTEX_DB` if set). Workspace files go under
`.cortex/workspace` (or `CORTEX_WORKSPACE` if set).

## Tools, approval, and audit

The default registry ships two local tools: `echo` and `write_workspace_file`.
There is no shell, network, or messaging tool. A tool runs only when the
agent and the mission both list that exact name in `allowedTools`, both grant
the capability the tool needs, and the action would not spend money.

The mock model copies optional `inputs.toolRequests` into the run. Those
requests are untrusted.

Permitted tool:

```bash
cortex agent create schemas/examples/ares-echo.agent.json
cortex mission create schemas/examples/echo-note.mission.json
cortex mission run echo-note
```

Prohibited tool (no file is written):

```bash
cortex agent create schemas/examples/ares-echo.agent.json
cortex mission create schemas/examples/denied-write.mission.json
cortex mission run denied-write
```

Human approval, bound to the exact tool and parameters:

```bash
cortex agent create schemas/examples/ares-tools.agent.json
cortex mission create schemas/examples/review-write.mission.json
cortex mission run review-write
cortex approval list
cortex approval approve <id>
```

Reject leaves the action unexecuted:

```bash
cortex approval reject <id>
```

Cancel stops a draft, queued, running, or waiting mission. Remaining tools
are not invoked:

```bash
cortex mission cancel review-write
```

R0 budget and step limits:

```bash
cortex agent create schemas/examples/ares-tools.agent.json
cortex mission create schemas/examples/budget-write.mission.json
cortex mission run budget-write

cortex agent create schemas/examples/ares-one-step.agent.json
cortex mission create schemas/examples/step-limit.mission.json
cortex mission run step-limit
```

Redacted audit export:

```bash
cortex audit export
cortex audit export --mission echo-note --output audit.json
```

Each of those scenarios needs its own working directory, or a cleared
`.cortex/` store, because agent and mission names are unique in one store.

If a process stops while a mission is `running`, the next `cortex` command
recovers that mission to `failed` and says so. Recovery never marks the
mission completed. A mission waiting in `awaiting_approval` stays waiting.

The v0.1 checklist, with the command used for each item, is in
[docs/v0.1-checklist.md](docs/v0.1-checklist.md).

## Studio

The CLI and Studio share `.cortex/cortex.db`. Start the API, then the web app:

```bash
cortex-api
```

In a second terminal, from `studio/`:

```bash
npm run dev
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000). The Next.js app proxies
`/api` to `http://127.0.0.1:8000`. Overview, agents, missions, approvals, and
audit read and write the real store. Load sample missions from Overview, or
create shipped examples from the Agents and Missions pages.

Teams, workflows, skills, knowledge, models, and integrations are navigation
only. Those pages state that the runtime does not provide them.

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
  api/            FastAPI operator API (`cortex-api`)
schemas/          Pydantic Agent and Mission resources
schemas/examples/ install and checklist configuration files
tests/unit/       schema, CLI, mock-run, persistence, tool, approval, report,
                  audit, and security tests
docs/             schema notes and the v0.1 checklist
studio/           Next.js Cortex Studio console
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
`schemas.mission.SAMPLE_MISSION`. Shipped JSON files live in
`schemas/examples/`.

## CLI

```bash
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
`cortex mission status` and `cortex mission run` work in a new process after
create.

Each mock model call and each tool request counts as one step. When
`maxSteps` is reached, remaining actions are not run.

## Develop

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

API tests cover overview, agent create, mission run and report, cancel,
approve, reject, and redacted audit.

## Security

See [SECURITY.md](SECURITY.md). Deny by default. R0 additional spending. No
paid APIs this week.
