# Cortex schemas (v1alpha1)

Day 1 defines two resources. Both reject unknown fields.

## Agent

`kind: Agent`

| Field | Notes |
| --- | --- |
| `metadata.name` | DNS-label style, required |
| `spec.role` | Required |
| `spec.department` | Required |
| `spec.model` | Required identifier; this week uses local/mock names |
| `spec.autonomy` | `supervised`, `autonomous`, or `restricted` |
| `spec.skills` | List of skill names |
| `spec.limits.maxSteps` | Positive integer |
| `spec.limits.maxRuntimeSeconds` | Positive integer |
| `spec.limits.budgetZAR` | Must be `0` (R0 additional spending) |
| `spec.permissions` | Defaults to denied on every capability; `allowedTools` defaults to empty |
| `spec.memory.enabled` / `scope` | Scope required when enabled |

Example: agent `ares`, role Business development specialist, department sales,
autonomy supervised, skills business-research / lead-qualification /
mission-reporting, maxSteps 30, maxRuntimeSeconds 900, budgetZAR 0,
filesystem workspace-only, network approved-destinations, messaging denied,
purchases denied, memory scoped to sales.

## Mission

`kind: Mission`

A mission is the unit of work.

| Field | Notes |
| --- | --- |
| `spec.objective` | Required |
| `spec.assignedAgents` | At least one agent name |
| `spec.inputs` | Object, default empty |
| `spec.expectedDeliverables` | At least one |
| `spec.dependencies` | Other mission names |
| `spec.deadline` | Optional timestamp |
| `spec.budget.amountZAR` | Must be `0` |
| `spec.permissionPolicy` | Same deny-by-default grants as Agent permissions, including `allowedTools` |
| `spec.requiredApprovals` | Actions that need a human decision |
| `spec.completionCriteria` | Required acceptance criteria |
| `status.state` | See states below; default `draft` |

States: `draft`, `queued`, `running`, `awaiting_approval`, `verifying`,
`completed`, `failed`, `cancelled`.

Completion is acceptance against `completionCriteria`. Agent self-report is
not a completion criterion.

Day 2 runs a mission with the mock model and then applies a deterministic
check. The sample mission stays in `verifying` because its criteria require a
workspace brief and human acceptance.

Day 3 persists mission `status.state` in SQLite. If a process stops while a
mission is `running`, the next open recovers it to `failed` and records why.
Recovery does not mark the mission completed.

Day 4 adds `allowedTools` on agent permissions and mission permission policy.
A tool runs only when both lists name that exact tool and both sides grant
the capability the tool needs. Optional mission `inputs.toolRequests` are
untrusted mock-model requests. Denials are persisted with the mission.

Day 5 binds `requiredApprovals[].action` to a tool name. When policy allows
the tool and that action is listed, the decision is review: the mission
moves to `awaiting_approval` and the tool does not run. The approval stores
the exact tool and parameters. Runtime also enforces `maxSteps` and the R0
`budgetZAR` cap.

Day 6 does not change the Agent or Mission schema. A finished mission
produces a structured completion report from `completionCriteria`. Audit
export is an operator command, not a stored schema resource.

Day 7 does not change the Agent or Mission schema. Install and checklist
runs use the JSON files in `schemas/examples/`.
