"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api, post } from "@/lib/api";
import type { MissionDetail } from "@/lib/types";

const CANCELLABLE = new Set(["draft", "queued", "running", "awaiting_approval"]);

export default function MissionDetailPage() {
  const params = useParams<{ name: string }>();
  const name = params.name;
  const [mission, setMission] = useState<MissionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setError(null);
      setMission(await api<MissionDetail>(`/api/missions/${name}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not load mission");
    }
  }

  useEffect(() => {
    void load();
    // Reload when the route name changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [name]);

  async function run() {
    setBusy(true);
    try {
      setMission(await post<MissionDetail>(`/api/missions/${name}/run`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "run failed");
    } finally {
      setBusy(false);
    }
  }

  async function cancel() {
    setBusy(true);
    try {
      setMission(await post<MissionDetail>(`/api/missions/${name}/cancel`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "cancel failed");
    } finally {
      setBusy(false);
    }
  }

  if (!mission && !error) {
    return <p className="text-sm text-muted">Loading mission…</p>;
  }

  if (!mission) {
    return (
      <div className="space-y-4">
        <PageHeader kicker="Missions" title={name} />
        <ErrorBanner message={error} />
      </div>
    );
  }

  const canStart = mission.state === "draft" || mission.state === "queued";
  const canCancel = CANCELLABLE.has(mission.state);

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Mission"
        title={mission.name}
        detail={mission.objective}
        actions={
          <>
            <Link href="/missions" className="self-center text-sm text-electric hover:underline">
              Back
            </Link>
            <Button tone="primary" onClick={() => void run()} disabled={busy || !canStart}>
              Start
            </Button>
            <Button tone="danger" onClick={() => void cancel()} disabled={busy || !canCancel}>
              Cancel
            </Button>
          </>
        }
      />
      <ErrorBanner message={error} />
      <div className="flex flex-wrap items-center gap-3">
        <StatusBadge value={mission.state} />
        <span className="font-mono text-xs text-muted">steps {mission.stepsUsed}</span>
        <span className="font-mono text-xs text-muted">spend R{mission.spentZAR}</span>
        {mission.pendingApprovalId ? (
          <Link href="/approvals" className="font-mono text-xs text-warn hover:underline">
            approval {mission.pendingApprovalId}
          </Link>
        ) : null}
      </div>
      {mission.recoveryNote ? <p className="text-sm text-warn">{mission.recoveryNote}</p> : null}
      {mission.limitNote ? <p className="text-sm text-warn">{mission.limitNote}</p> : null}

      <section className="border border-line bg-panel p-4">
        <h3 className="text-sm font-medium">Model result</h3>
        {mission.lastResult ? (
          <div className="mt-3 space-y-2 text-sm">
            <p>
              <span className="text-muted">model</span> {mission.lastResult.model}
            </p>
            <p>
              <span className="text-muted">claimed finished</span>{" "}
              {String(mission.lastResult.claimedFinished)}
            </p>
            <p className="text-muted">{mission.lastResult.summary}</p>
          </div>
        ) : (
          <p className="mt-2 text-sm text-muted">The mock model has not run.</p>
        )}
      </section>

      <section>
        <h3 className="mb-2 text-sm font-medium">Tool outcomes</h3>
        {mission.toolOutcomes.length === 0 ? (
          <EmptyState title="No tool outcomes" detail="Denied, reviewed, and executed tools appear here after a run." />
        ) : (
          <ul className="border border-line">
            {mission.toolOutcomes.map((item, index) => (
              <li key={`${item.name}-${index}`} className="border-b border-line px-4 py-3 text-sm last:border-b-0">
                <span className="font-mono">{item.name || "<empty>"}</span>
                <span className="ml-3 text-muted">{item.reason}</span>
                <span className="ml-3 font-mono text-xs">
                  {item.invoked ? "invoked" : "not invoked"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="border border-line bg-panel p-4">
        <h3 className="text-sm font-medium">Completion report</h3>
        {mission.report ? (
          <div className="mt-3 space-y-3 text-sm">
            <p>
              status {mission.report.status} · completed {String(mission.report.completed)} · claimed
              finished {String(mission.report.claimedFinished)}
            </p>
            <ul className="space-y-1">
              {mission.report.criteria.map((item) => (
                <li key={item.criterion}>
                  <span className={item.passed ? "text-ok" : "text-danger"}>
                    {item.passed ? "pass" : "fail"}
                  </span>{" "}
                  {item.criterion}
                </li>
              ))}
            </ul>
            <p className="font-mono text-xs text-muted">
              artifacts: {mission.report.artifacts.length ? mission.report.artifacts.join(", ") : "none"}
            </p>
          </div>
        ) : (
          <p className="mt-2 text-sm text-muted">
            A report is written when the mission finishes: verifying, completed, failed, or cancelled.
          </p>
        )}
      </section>
    </div>
  );
}
