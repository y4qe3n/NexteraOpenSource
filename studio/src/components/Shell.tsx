"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PRIMARY = [
  { href: "/", label: "Overview" },
  { href: "/agents", label: "Agents" },
  { href: "/missions", label: "Missions" },
  { href: "/approvals", label: "Approvals" },
  { href: "/audit", label: "Audit" },
];

const LATER = [
  { href: "/teams", label: "Teams" },
  { href: "/workflows", label: "Workflows" },
  { href: "/skills", label: "Skills" },
  { href: "/knowledge", label: "Knowledge" },
  { href: "/models", label: "Models" },
  { href: "/integrations", label: "Integrations" },
];

function NavLink({ href, label }: { href: string; label: string }) {
  const pathname = usePathname();
  const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
  return (
    <Link
      href={href}
      className={`block border-l-2 px-4 py-2 text-sm ${
        active
          ? "border-electric bg-midnight text-platinum"
          : "border-transparent text-muted hover:bg-midnight hover:text-platinum"
      }`}
    >
      {label}
    </Link>
  );
}

export function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-obsidian text-platinum">
      <aside className="flex w-56 shrink-0 flex-col border-r border-line bg-midnight">
        <div className="border-b border-line px-4 py-5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-electric">
            Nextera
          </p>
          <h1 className="mt-1 text-lg font-medium">Cortex Studio</h1>
          <p className="mt-2 font-mono text-[11px] text-muted">local mock runtime</p>
        </div>
        <nav className="flex-1 py-3">
          {PRIMARY.map((item) => (
            <NavLink key={item.href} {...item} />
          ))}
          <p className="mt-5 px-4 pb-2 font-mono text-[10px] uppercase tracking-[0.16em] text-muted">
            Later
          </p>
          {LATER.map((item) => (
            <NavLink key={item.href} {...item} />
          ))}
        </nav>
        <div className="border-t border-line px-4 py-4 font-mono text-[11px] text-muted">
          R0 spend · deny by default
        </div>
      </aside>
      <main className="min-w-0 flex-1 px-8 py-7">{children}</main>
    </div>
  );
}
