export type Agent = {
  apiVersion: string;
  kind: "Agent";
  metadata: { name: string };
  spec: {
    role: string;
    department: string;
    model: string;
    autonomy: string;
    skills: string[];
    limits: { maxSteps: number; maxRuntimeSeconds: number; budgetZAR: number };
    permissions: {
      filesystem: string;
      network: string;
      messaging: string;
      purchases: string;
      allowedTools: string[];
    };
    memory: { enabled: boolean; scope: string };
  };
};

export type MissionSummary = {
  name: string;
  state: string;
  objective: string;
  assignedAgents: string[];
  stepsUsed: number;
  spentZAR: number;
  pendingApprovalId: string | null;
  recoveryNote: string | null;
  limitNote: string | null;
  active: boolean;
};

export type ToolOutcome = {
  name: string;
  allowed: boolean;
  invoked: boolean;
  reason: string;
  output: string | null;
  reviewRequired: boolean;
};

export type CompletionReport = {
  mission: string;
  objective: string;
  status: string;
  completed: boolean;
  claimedFinished: boolean;
  criteria: { criterion: string; passed: boolean }[];
  artifacts: string[];
};

export type MissionDetail = MissionSummary & {
  document: Record<string, unknown>;
  lastResult: {
    model: string;
    claimedFinished: boolean;
    summary: string;
    deliverables: Record<string, string>;
    toolRequests: { name: string; arguments: Record<string, unknown> }[];
  } | null;
  completion: {
    satisfied: boolean;
    unmet: string[];
    criteria: { criterion: string; passed: boolean }[];
  } | null;
  toolOutcomes: ToolOutcome[];
  pendingRequests: { name: string; arguments: Record<string, unknown> }[];
  report: CompletionReport | null;
};

export type Approval = {
  id: string;
  missionName: string;
  toolName: string;
  arguments: Record<string, unknown>;
  fingerprint: string;
  status: string;
  reason: string | null;
};

export type AuditEvent = {
  id: string;
  timestamp: string;
  eventType: string;
  agent: string;
  mission: string;
  tool: string;
  decision: string;
  reason: string;
  policyVersion: string;
  details: Record<string, unknown>;
};

export type Overview = {
  agents: Agent[];
  agentCount: number;
  missions: MissionSummary[];
  missionCount: number;
  activeMissions: MissionSummary[];
  activeMissionCount: number;
  pendingApprovals: Approval[];
  pendingApprovalCount: number;
  spendZAR: number;
  budgetZAR: number;
  missionCounts: Record<string, number>;
  paidApis: boolean;
};

export type AuditExport = {
  kind: string;
  redacted: boolean;
  mission: string | null;
  eventCount: number;
  events: AuditEvent[];
};
