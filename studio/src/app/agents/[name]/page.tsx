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
        <PageHeader title={name} />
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
    <div className="space-y-8">
      <PageHeader
        title={agent.metadata.name}
        detail={agent.spec.role}
        actions={
          <Link href="/agents" className="text-sm text-electric hover:underline">
            Back to agents
          </Link>
        }
      />
      <dl className="grid border border-line bg-bench md:grid-cols-3">
        <Field label="Department" value={agent.spec.department} />
        <Field label="Model" value={agent.spec.model} />
        <Field label="Autonomy" value={agent.spec.autonomy} />
        <Field label="Max steps" value={String(agent.spec.limits.maxSteps)} />
        <Field label="Max runtime" value={`${agent.spec.limits.maxRuntimeSeconds}s`} />
        <Field label="Budget" value={`R${agent.spec.limits.budgetZAR}`} />
      </dl>
      <section className="border border-line bg-bench p-5">
        <h2 className="text-base font-medium">Permissions</h2>
        <dl className="mt-4 grid grid-cols-1 border-t border-line text-sm md:grid-cols-2">
          <Perm label="Filesystem" value={permissions.filesystem} />
          <Perm label="Network" value={permissions.network} />
          <Perm label="Messaging" value={permissions.messaging} />
          <Perm label="Purchases" value={permissions.purchases} />
        </dl>
        <p className="mt-4 font-mono text-xs text-muted">
          Allowed tools:{" "}
          {permissions.allowedTools.length
            ? permissions.allowedTools.join(", ")
            : "none (deny by default)"}
        </p>
      </section>
      <section>
        <h2 className="mb-3 text-base font-medium">Skills</h2>
        {agent.spec.skills.length === 0 ? (
          <EmptyState title="No skills listed" detail="This agent document has an empty skills list." />
        ) : (
          <ul className="border border-line">
            {agent.spec.skills.map((skill) => (
              <li key={skill} className="border-b border-line px-4 py-3 font-mono text-sm last:border-b-0">
                {skill}
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="border border-line bg-bench p-5 text-sm">
        <h2 className="font-medium">Memory</h2>
        <p className="mt-2 text-muted">
          {agent.spec.memory.enabled
            ? `Enabled, scope ${agent.spec.memory.scope}`
            : "Disabled"}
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
    <div className="border-b border-line px-5 py-4 md:border-r md:[&:nth-child(3n)]:border-r-0">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="mt-1 text-sm">{value}</dd>
    </div>
  );
}

function Perm({ label, value }: { label: string; value: string }) {
  return (
    <div className="grid w-full grid-cols-[7.5rem_minmax(0,1fr)] items-baseline gap-3 border-b border-line py-2 md:odd:pr-6 md:even:border-l md:even:pl-6">
      <dt className="text-muted">{label}</dt>
      <dd className="min-w-0 font-mono text-xs break-words">{value}</dd>
    </div>
  );
}
