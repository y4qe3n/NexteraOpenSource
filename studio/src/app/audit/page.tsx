"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";
import type { AuditExport } from "@/lib/types";

export default function AuditPage() {
  const [data, setData] = useState<AuditExport | null>(null);
  const [mission, setMission] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function load(filter = mission) {
    try {
      setError(null);
      const query = filter.trim() ? `?mission=${encodeURIComponent(filter.trim())}` : "";
      setData(await api<AuditExport>(`/api/audit${query}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not load audit");
    }
  }

  useEffect(() => {
    void load("");
    // Load the full export once on mount.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-8">
      <PageHeader
        title="Audit"
        detail="Redacted events from the runtime. Secrets and raw credentials are replaced before this page receives them."
        actions={
          <form
            className="flex flex-wrap gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              void load();
            }}
          >
            <label className="sr-only" htmlFor="audit-mission">
              Filter by mission name
            </label>
            <input
              id="audit-mission"
              name="mission"
              value={mission}
              onChange={(event) => setMission(event.target.value)}
              placeholder="Mission name…"
              autoComplete="off"
              spellCheck={false}
              className="min-h-11 border border-line bg-midnight px-3 text-sm text-platinum"
            />
            <Button type="submit">Filter audit</Button>
          </form>
        }
      />
      <ErrorBanner message={error} />
      {!data ? (
        <p className="text-sm text-muted">Loading audit…</p>
      ) : data.events.length === 0 ? (
        <EmptyState
          title="No audit events"
          detail="Tool requests, policy decisions, approvals, denials, and execution results appear after a mission runs."
        />
      ) : (
        <>
          <p className="font-mono text-xs text-muted">
            {data.eventCount} events · redacted {String(data.redacted)}
          </p>
          <div className="overflow-x-auto border border-line">
            <table className="w-full text-left text-sm">
              <thead className="bg-midnight text-muted">
                <tr>
                  <th className="px-3 py-3 font-medium">Time</th>
                  <th className="px-3 py-3 font-medium">Type</th>
                  <th className="px-3 py-3 font-medium">Mission</th>
                  <th className="px-3 py-3 font-medium">Tool</th>
                  <th className="px-3 py-3 font-medium">Decision</th>
                  <th className="px-3 py-3 font-medium">Reason</th>
                </tr>
              </thead>
              <tbody>
                {data.events.map((event) => (
                  <tr key={event.id} className="border-t border-line align-top hover:bg-midnight">
                    <td className="px-3 py-3 font-mono text-[11px] text-muted">
                      {formatTimestamp(event.timestamp)}
                    </td>
                    <td className="px-3 py-3 font-mono text-xs">{event.eventType}</td>
                    <td className="px-3 py-3">{event.mission}</td>
                    <td className="px-3 py-3 font-mono text-xs">{event.tool || "—"}</td>
                    <td className="px-3 py-3">{event.decision}</td>
                    <td className="px-3 py-3 text-muted">
                      {event.reason}
                      {Object.keys(event.details).length ? (
                        <pre className="mt-2 max-w-xl overflow-x-auto font-mono text-[11px] text-platinum">
                          {JSON.stringify(event.details, null, 2)}
                        </pre>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

function formatTimestamp(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "medium",
  }).format(date);
}
