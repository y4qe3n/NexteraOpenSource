"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { api, post } from "@/lib/api";
import type { MissionSummary } from "@/lib/types";

export default function MissionsPage() {
  const [missions, setMissions] = useState<MissionSummary[]>([]);
  const [examples, setExamples] = useState<string[]>([]);
  const [selected, setSelected] = useState("review-write.mission.json");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setError(null);
      const [list, files] = await Promise.all([
        api<{ missions: MissionSummary[] }>("/api/missions"),
        api<{ missions: string[] }>("/api/examples"),
      ]);
      setMissions(list.missions);
      setExamples(files.missions);
      if (files.missions.length && !files.missions.includes(selected)) {
        setSelected(files.missions[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not load missions");
    }
  }

  useEffect(() => {
    void load();
    // Load once on mount; later refreshes are explicit.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function createExample() {
    setBusy(true);
    try {
      await post(`/api/examples/${selected}`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not create mission");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Missions"
        detail="Open a mission to start or cancel it, then read status and the completion report from the runtime."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <label className="sr-only" htmlFor="mission-example">
              Mission example
            </label>
            <select
              id="mission-example"
              value={selected}
              onChange={(event) => setSelected(event.target.value)}
              className="min-h-11 border border-line bg-midnight px-3 text-sm text-platinum"
            >
              {examples.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
            <Button tone="primary" onClick={() => void createExample()} disabled={busy || !selected}>
              {busy ? "Creating…" : "Create from example"}
            </Button>
          </div>
        }
      />
      <ErrorBanner message={error} />
      {missions.length === 0 ? (
        <EmptyState
          title="No missions in the store"
          detail="Create the assigned agent first, then create a shipped mission example. Names are unique in one store."
        />
      ) : (
        <div className="overflow-x-auto border border-line">
          <table className="w-full text-left text-sm">
            <thead className="bg-midnight text-muted">
              <tr>
                <th className="px-4 py-3 font-medium">Mission</th>
                <th className="px-4 py-3 font-medium">State</th>
                <th className="px-4 py-3 font-medium">Agents</th>
                <th className="px-4 py-3 font-medium">Steps</th>
                <th className="px-4 py-3 font-medium">Spend</th>
              </tr>
            </thead>
            <tbody>
              {missions.map((mission) => (
                <tr key={mission.name} className="border-t border-line hover:bg-midnight">
                  <td className="whitespace-nowrap px-4 py-3">
                    <Link href={`/missions/${mission.name}`} className="text-electric hover:underline">
                      {mission.name}
                    </Link>
                    <p className="mt-1 max-w-xl text-xs text-muted">{mission.objective}</p>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={mission.state} />
                  </td>
                  <td className="px-4 py-3 font-mono text-xs">{mission.assignedAgents.join(", ")}</td>
                  <td className="tabular px-4 py-3 font-mono text-xs">{mission.stepsUsed}</td>
                  <td className="tabular px-4 py-3 font-mono text-xs">R{mission.spentZAR}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
