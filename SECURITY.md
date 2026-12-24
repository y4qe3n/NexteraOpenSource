# Security notes — Cortex v0.1

These rules apply to the foundation in this repository. Runtime enforcement
lands on later days of the one-week plan; the schema and defaults already
encode the same posture.

## Deny by default

Capabilities start denied. Agent `permissions` and mission `permissionPolicy`
default every field to `denied` when omitted:

- filesystem
- network
- messaging
- purchases
- allowedTools (empty list: no tool may run)

A grant must be explicit (`workspace-only`, `approved-destinations`, and so
on). Unknown permission values are rejected. Extra fields on Agent and Mission
documents are rejected so a typo cannot silently widen a policy.

Purchases stay `denied`. v0.1 allows **R0 additional spending** only:
`budgetZAR` / `amountZAR` must be `0`.

## Model-generated tool requests are untrusted

Any tool request that originates from a model is untrusted input. It is not
authority to read files, open the network, send messages, spend money, or
change policy. Day 4 adds a tool registry and a policy check: the gateway
evaluates agent permissions and mission policy before invocation. A
prohibited or unlisted tool is denied and is not run. The default registry
has no shell, network, or messaging tool.

## Agents cannot modify their own policies

An agent may not edit its Agent spec, mission permission policy, limits,
approvals, or security notes. Policy changes are an operator action. Schema
validation does not provide a self-update path.

## No unrestricted shell by default

There is no default shell tool, no `filesystem: unrestricted`, and no host
network grant. Filesystem access, when granted, is `workspace-only`. Network
access, when granted, is `approved-destinations`.

## Approvals bound to the exact action and parameters

Supervised work requires human approval. An approval is bound to the exact
action and its parameters, not to a vague mission-level yes. Day 1 records
`requiredApprovals[].action`. Day 5 binds approval to the exact tool and
parameters: when policy says review, the mission moves to
`awaiting_approval` and the tool does not run. Changing the recipient, path,
or payload after the approval is created must not execute. Reject leaves
the action unexecuted. Cancel stops a running or waiting mission without
marking it completed.

An agent claiming it finished is not completion. Completion requires the
mission `completionCriteria`. Day 6 writes a structured completion report
from those criteria. Injected instructions in model output or tool
arguments cannot bypass an approval gate. An approval cannot be reused for
different parameters. A denied tool has no side effect.

## R0 additional spending

This week spends **R0**. No paid APIs. No real model-provider calls. Agent
and mission budgets are schema-capped at `0`. Runtime denies any action
that would spend money.

## No real provider calls this week

Day 2 ships a mock model that runs one mission with no API cost. The mock
adapter is local and deterministic. Day 3 stores agents, missions, and run
status in a local SQLite file. Day 4 checks tool requests against policy
before any local tool runs. Day 5 adds parameter-bound approval, cancel,
step limits, and R0 deny. Day 6 records audit events and exports a
redacted history. Secrets and raw credentials must not appear in that
export. Model private reasoning is not stored. Day 7 documents local
install. Studio reads that same redacted export through the local API.
The mock adapter stays local. Do not add provider SDKs, API keys,
or network calls to paid services in this week's work. A model claiming it
finished is not completion. A restart mid-run must not mark a mission
completed.

## Out of scope for this week

Real model providers, multi-agent teams, workflows, memory runtime, vault,
and integrations remain outside this runtime. Studio is an operator console
over the existing deny-by-default store. It must not add a second source of
truth, weaken approvals, or call paid APIs.
