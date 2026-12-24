"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api, post } from "@/lib/api";
import type { Approval } from "@/lib/types";

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function load() {
    try {
      setError(null);
      const data = await api<{ approvals: Approval[] }>("/api/approvals");
      setApprovals(data.approvals);
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not load approvals");
    }
  }

  useEffect(() => {
    void load();
    // Load once on mount; later refreshes are explicit.
  }, []);

  async function decide(id: string, action: "approve" | "reject") {
    setBusyId(id);
    try {
      await post(`/api/approvals/${id}/${action}`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : `${action} failed`);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Approvals"
        detail="Each record is bound to one tool and its exact parameters. Approve resumes that action. Reject leaves it unexecuted."
        actions={<Button onClick={() => void load()}>Refresh</Button>}
      />
      <ErrorBanner message={error} />
      {approvals.length === 0 ? (
        <EmptyState
          title="No approval records"
          detail="Start review-write after creating ares with tool permissions. The runtime will pause and list the pending action here."
        />
      ) : (
        <div className="space-y-4">
          {approvals.map((item) => (
            <article key={item.id} className="border border-line bg-bench p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="font-mono text-sm">{item.id}</p>
                  <p className="mt-1 text-sm text-muted">
                    <Link href={`/missions/${item.missionName}`} className="text-electric hover:underline">
                      {item.missionName}
                    </Link>{" "}
                    · {item.toolName}
                  </p>
                </div>
                <StatusBadge value={item.status} />
              </div>
              <p className="mt-4 text-sm text-muted">Bound parameters</p>
              <pre className="mt-2 overflow-x-auto border border-line bg-midnight p-3 font-mono text-xs text-platinum">
                {JSON.stringify(item.arguments, null, 2)}
              </pre>
              {item.reason ? <p className="mt-2 text-sm text-muted">{item.reason}</p> : null}
              {item.status === "pending" ? (
                <div className="mt-4 flex gap-2">
                  <Button
                    tone="primary"
                    disabled={busyId === item.id}
                    onClick={() => void decide(item.id, "approve")}
                  >
                    {busyId === item.id ? "Saving…" : "Approve action"}
                  </Button>
                  <Button
                    tone="danger"
                    disabled={busyId === item.id}
                    onClick={() => void decide(item.id, "reject")}
                  >
                    Reject action
                  </Button>
                </div>
              ) : null}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
