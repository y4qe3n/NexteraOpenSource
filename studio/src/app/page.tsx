"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api, post } from "@/lib/api";
import type { Overview } from "@/lib/types";

export default function OverviewPage() {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setError(null);
      setData(await api<Overview>("/api/overview"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not load overview");
    }
  }

  useEffect(() => {
    void load();
    // Load once on mount; later refreshes are explicit.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function bootstrap() {
    setBusy(true);
    try {
      await post("/api/bootstrap");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "bootstrap failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Runtime"
        title="Overview"
        detail="Counts come from the local SQLite store. Spend stays at R0. The mock model is the only adapter."
        actions={
          <>
            <Button onClick={() => void load()}>Refresh</Button>
            <Button tone="primary" onClick={() => void bootstrap()} disabled={busy}>
              Load sample missions
            </Button>
          </>
        }
      />
      <ErrorBanner message={error} />
      {!data ? (
        <p className="text-sm text-muted">Loading runtime…</p>
      ) : (
        <>
          <div className="grid gap-3 md:grid-cols-4">
            <Metric label="Active missions" value={String(data.activeMissionCount)} />
            <Metric label="Available agents" value={String(data.agentCount)} />
            <Metric label="Pending approvals" value={String(data.pendingApprovalCount)} />
            <Metric label="Spend" value={`R${data.spendZAR}`} hint="budget R0" />
          </div>

          {data.agentCount === 0 && data.missionCount === 0 ? (
            <EmptyState
              title="The store is empty"
              detail="Load the shipped sample agent and missions, or create them from the Agents and Missions pages. Nothing here is demo fiction: each row is a real runtime record."
            />
          ) : null}

          <section>
            <h3 className="mb-3 text-sm font-medium">Active missions</h3>
            {data.activeMissions.length === 0 ? (
              <EmptyState
                title="No active missions"
                detail="Draft, queued, running, awaiting approval, and verifying missions appear here."
              />
            ) : (
              <MissionTable rows={data.activeMissions} />
            )}
          </section>

          <section>
            <h3 className="mb-3 text-sm font-medium">Pending approvals</h3>
            {data.pendingApprovals.length === 0 ? (
              <EmptyState
                title="No pending approvals"
                detail="A mission pauses here when policy requires a human decision bound to the exact tool and parameters."
              />
            ) : (
              <div className="border border-line">
                {data.pendingApprovals.map((item) => (
                  <Link
                    key={item.id}
                    href="/approvals"
                    className="flex items-center justify-between border-b border-line px-4 py-3 last:border-b-0 hover:bg-midnight"
                  >
                    <div>
                      <p className="font-mono text-sm">{item.id}</p>
                      <p className="text-sm text-muted">
                        {item.missionName} · {item.toolName}
                      </p>
                    </div>
                    <StatusBadge value={item.status} />
                  </Link>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

function Metric({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="border border-line bg-panel px-4 py-4">
      <p className="font-mono text-[11px] uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-2 text-3xl font-medium">{value}</p>
      {hint ? <p className="mt-1 font-mono text-[11px] text-muted">{hint}</p> : null}
    </div>
  );
}

function MissionTable({
  rows,
}: {
  rows: Overview["activeMissions"];
}) {
  return (
    <div className="overflow-x-auto border border-line">
      <table className="w-full text-left text-sm">
        <thead className="bg-midnight font-mono text-[11px] uppercase tracking-wide text-muted">
          <tr>
            <th className="px-4 py-2 font-medium">Mission</th>
            <th className="px-4 py-2 font-medium">State</th>
            <th className="px-4 py-2 font-medium">Agents</th>
            <th className="px-4 py-2 font-medium">Objective</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name} className="border-t border-line">
              <td className="px-4 py-3">
                <Link href={`/missions/${row.name}`} className="text-electric hover:underline">
                  {row.name}
                </Link>
              </td>
              <td className="px-4 py-3">
                <StatusBadge value={row.state} />
              </td>
              <td className="px-4 py-3 font-mono text-xs">{row.assignedAgents.join(", ")}</td>
              <td className="px-4 py-3 text-muted">{row.objective}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
