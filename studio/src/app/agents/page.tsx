"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { api, post } from "@/lib/api";
import type { Agent } from "@/lib/types";

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [examples, setExamples] = useState<string[]>([]);
  const [selected, setSelected] = useState("ares-tools.agent.json");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      setError(null);
      const [list, files] = await Promise.all([
        api<{ agents: Agent[] }>("/api/agents"),
        api<{ agents: string[] }>("/api/examples"),
      ]);
      setAgents(list.agents);
      setExamples(files.agents);
      if (files.agents.length && !files.agents.includes(selected)) {
        setSelected(files.agents[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "could not load agents");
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
      setError(err instanceof Error ? err.message : "could not create agent");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Agents"
        detail="Configured agents stored by the runtime. Open one to inspect role, limits, and deny-by-default permissions."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <label className="sr-only" htmlFor="agent-example">
              Agent example
            </label>
            <select
              id="agent-example"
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
      {agents.length === 0 ? (
        <EmptyState
          title="No agents in the store"
          detail="Create a shipped example such as ares-tools.agent.json. The API writes the same record the CLI would create."
        />
      ) : (
        <div className="overflow-x-auto border border-line">
          <table className="w-full text-left text-sm">
            <thead className="bg-midnight text-muted">
              <tr>
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Role</th>
                <th className="px-4 py-3 font-medium">Department</th>
                <th className="px-4 py-3 font-medium">Model</th>
                <th className="px-4 py-3 font-medium">Autonomy</th>
              </tr>
            </thead>
            <tbody>
              {agents.map((agent) => (
                <tr key={agent.metadata.name} className="border-t border-line hover:bg-midnight">
                  <td className="px-4 py-3">
                    <Link
                      href={`/agents/${agent.metadata.name}`}
                      className="text-electric hover:underline"
                    >
                      {agent.metadata.name}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{agent.spec.role}</td>
                  <td className="px-4 py-3 text-muted">{agent.spec.department}</td>
                  <td className="px-4 py-3 font-mono text-xs">{agent.spec.model}</td>
                  <td className="px-4 py-3">{agent.spec.autonomy}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
