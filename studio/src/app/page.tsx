"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import CountUp from "@/components/react-bits/CountUp";
import SpotlightCard from "@/components/react-bits/SpotlightCard";
import { StatusBadge } from "@/components/StatusBadge";
import { api, post } from "@/lib/api";
import { prefersReducedMotion } from "@/lib/motion";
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
    <div className="space-y-8">
      <PageHeader
        title="Overview"
        detail="Counts come from the local SQLite store. Spend stays at R0. The mock model is the only adapter."
        actions={
          <>
            <Button onClick={() => void load()}>Refresh</Button>
            <Button tone="primary" onClick={() => void bootstrap()} disabled={busy}>
              {busy ? "Loading sample missions…" : "Load sample missions"}
            </Button>
          </>
        }
      />
      <ErrorBanner message={error} />
      {!data ? (
        <p className="text-sm text-muted">Loading runtime…</p>
      ) : (
        <>
          <SpotlightCard
            theme="light"
            spotlightColor="#8ec5ff"
            className="glass overflow-hidden rounded-[22px] border-0 bg-transparent p-0 shadow-none"
          >
            <dl className="grid grid-cols-2 xl:grid-cols-4">
              <Metric label="Active missions" value={data.activeMissionCount} />
              <Metric label="Available agents" value={data.agentCount} />
              <Metric label="Pending approvals" value={data.pendingApprovalCount} />
              <Metric label="Spend" value={data.spendZAR} prefix="R" hint="budget R0" />
            </dl>
          </SpotlightCard>

          {data.agentCount === 0 && data.missionCount === 0 ? (
            <EmptyState
              title="The store is empty"
              detail="Load the shipped sample agent and missions, or create them from the Agents and Missions pages. Each row is a real runtime record."
            />
          ) : null}

          <div className="grid gap-8 xl:grid-cols-[minmax(0,1.4fr)_minmax(18rem,0.8fr)]">
            <section>
              <div className="mb-3 flex items-baseline justify-between gap-3">
                <h2 className="text-base font-medium">Active missions</h2>
                <Link href="/missions" className="text-sm text-electric hover:underline">
                  All missions
                </Link>
              </div>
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
              <div className="mb-3 flex items-baseline justify-between gap-3">
                <h2 className="text-base font-medium">Pending approvals</h2>
                <Link href="/approvals" className="text-sm text-electric hover:underline">
                  Open desk
                </Link>
              </div>
              {data.pendingApprovals.length === 0 ? (
                <EmptyState
                  title="No pending approvals"
                  detail="A mission pauses here when policy requires a human decision bound to the exact tool and parameters."
                />
              ) : (
                <div className="glass overflow-hidden">
                  {data.pendingApprovals.map((item) => (
                    <Link
                      key={item.id}
                      href="/approvals"
                      className="flex items-center justify-between gap-3 border-b border-white/50 px-4 py-3 last:border-b-0 hover:bg-white/40"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-mono text-sm">{item.id}</p>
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
          </div>
        </>
      )}
    </div>
  );
}

function Metric({
  label,
  value,
  hint,
  prefix,
}: {
  label: string;
  value: number;
  hint?: string;
  prefix?: string;
}) {
  const [reduceMotion, setReduceMotion] = useState(false);

  useEffect(() => {
    setReduceMotion(prefersReducedMotion());
  }, []);

  return (
    <div className="border-b border-white/50 px-4 py-4 odd:border-r xl:border-b-0 xl:border-r xl:px-5 xl:py-5 xl:last:border-r-0">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="tabular mt-2 text-2xl font-medium tracking-[-0.03em] xl:text-3xl">
        {reduceMotion ? (
          <>
            {prefix}
            {value}
          </>
        ) : (
          <CountUp to={value} duration={0.7} trigger="load" prefix={prefix} />
        )}
      </dd>
      {hint ? <p className="mt-1 text-xs text-muted">{hint}</p> : null}
    </div>
  );
}

function MissionTable({
  rows,
}: {
  rows: Overview["activeMissions"];
}) {
  return (
    <div className="glass overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="bg-white/35 text-muted">
          <tr>
            <th className="px-4 py-3 font-medium">Mission</th>
            <th className="px-4 py-3 font-medium">State</th>
            <th className="px-4 py-3 font-medium">Agents</th>
            <th className="px-4 py-3 font-medium">Objective</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name} className="border-t border-white/50 hover:bg-white/35">
              <td className="whitespace-nowrap px-4 py-3">
                <Link href={`/missions/${row.name}`} className="text-electric hover:underline">
                  {row.name}
                </Link>
              </td>
              <td className="whitespace-nowrap px-4 py-3">
                <StatusBadge value={row.state} />
              </td>
              <td className="whitespace-nowrap px-4 py-3 font-mono text-xs">{row.assignedAgents.join(", ")}</td>
              <td className="max-w-xs truncate px-4 py-3 text-muted">{row.objective}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
