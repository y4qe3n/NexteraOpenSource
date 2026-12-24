"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";
import type { Agent } from "@/lib/types";

export default function AgentDetailPage() {
  const params = useParams<{ name: string }>();
  const name = params.name;
  const [agent, setAgent] = useState<Agent | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        setError(null);
        const data = await api<Agent>(`/api/agents/${name}`);
        if (!cancelled) {
          setAgent(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "could not load agent");
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [name]);

  if (error) {
    return (
      <div className="space-y-4">
        <PageHeader kicker="Agents" title={name} />
        <ErrorBanner message={error} />
        <Link href="/agents" className="text-sm text-electric hover:underline">
          Back to agents
        </Link>
      </div>
    );
  }

  if (!agent) {
    return <p className="text-sm text-muted">Loading agent…</p>;
  }

  const permissions = agent.spec.permissions;
  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Configured agent"
        title={agent.metadata.name}
        detail={agent.spec.role}
        actions={
          <Link href="/agents" className="text-sm text-electric hover:underline">
            Back to agents
          </Link>
        }
      />
      <div className="grid gap-3 md:grid-cols-3">
        <Field label="Department" value={agent.spec.department} />
        <Field label="Model" value={agent.spec.model} />
        <Field label="Autonomy" value={agent.spec.autonomy} />
        <Field label="Max steps" value={String(agent.spec.limits.maxSteps)} />
        <Field label="Max runtime" value={`${agent.spec.limits.maxRuntimeSeconds}s`} />
        <Field label="Budget" value={`R${agent.spec.limits.budgetZAR}`} />
      </div>
      <section className="border border-line bg-panel p-4">
        <h3 className="text-sm font-medium">Permissions</h3>
        <dl className="mt-3 grid gap-2 text-sm md:grid-cols-2">
          <Perm label="Filesystem" value={permissions.filesystem} />
          <Perm label="Network" value={permissions.network} />
          <Perm label="Messaging" value={permissions.messaging} />
          <Perm label="Purchases" value={permissions.purchases} />
        </dl>
        <p className="mt-4 font-mono text-xs text-muted">
          allowedTools:{" "}
          {permissions.allowedTools.length
            ? permissions.allowedTools.join(", ")
            : "none (deny by default)"}
        </p>
      </section>
      <section>
        <h3 className="mb-2 text-sm font-medium">Skills</h3>
        {agent.spec.skills.length === 0 ? (
          <EmptyState title="No skills listed" detail="This agent document has an empty skills list." />
        ) : (
          <ul className="border border-line">
            {agent.spec.skills.map((skill) => (
              <li key={skill} className="border-b border-line px-4 py-2 font-mono text-sm last:border-b-0">
                {skill}
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="border border-line bg-panel p-4 text-sm">
        <h3 className="font-medium">Memory</h3>
        <p className="mt-2 text-muted">
          {agent.spec.memory.enabled
            ? `enabled · scope ${agent.spec.memory.scope}`
            : "disabled"}
        </p>
        <p className="mt-2 text-muted">
          Memory runtime is not active in this build. The field is shown from the stored agent document.
        </p>
      </section>
    </div>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="border border-line bg-panel px-4 py-3">
      <p className="font-mono text-[11px] uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-1 text-sm">{value}</p>
    </div>
  );
}

function Perm({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4 border-b border-line py-2">
      <dt className="text-muted">{label}</dt>
      <dd className="font-mono text-xs">{value}</dd>
    </div>
  );
}
