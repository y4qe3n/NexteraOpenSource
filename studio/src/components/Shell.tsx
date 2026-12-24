"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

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

function NavLink({
  href,
  label,
  onNavigate,
}: {
  href: string;
  label: string;
  onNavigate?: () => void;
}) {
  const pathname = usePathname();
  const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
  return (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={`flex min-h-11 items-center border-l-2 px-4 text-sm transition-[background-color,color,border-color] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] ${
        active
          ? "border-electric bg-bench text-platinum"
          : "border-transparent text-muted hover:bg-bench hover:text-platinum"
      }`}
    >
      {label}
    </Link>
  );
}

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="flex min-h-screen bg-obsidian text-platinum">
      <aside
        id="studio-nav"
        className={`fixed inset-y-0 left-0 z-30 flex w-60 shrink-0 flex-col border-r border-line bg-midnight transition-transform duration-200 ease-[cubic-bezier(0.23,1,0.32,1)] md:static md:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="border-b border-line px-5 py-6">
          <p className="text-[11px] font-medium tracking-[0.22em] text-electric">
            Nextera
          </p>
          <p className="mt-1 text-xl font-medium tracking-[-0.03em]">Cortex Studio</p>
          <p className="mt-2 text-xs text-muted">Local mock runtime</p>
        </div>
        <nav className="flex-1 overflow-y-auto py-3" aria-label="Studio">
          {PRIMARY.map((item) => (
            <NavLink key={item.href} {...item} onNavigate={() => setOpen(false)} />
          ))}
          <p className="mt-6 px-4 pb-2 text-xs text-muted">Not in this runtime</p>
          {LATER.map((item) => (
            <NavLink key={item.href} {...item} onNavigate={() => setOpen(false)} />
          ))}
        </nav>
        <div className="border-t border-line px-5 py-4 text-xs text-muted">
          Spend stays at R0. Tools deny by default.
        </div>
      </aside>

      {open ? (
        <button
          type="button"
          className="fixed inset-0 z-20 bg-obsidian/70 md:hidden"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-3 border-b border-line bg-midnight px-4 py-3 md:px-8">
          <button
            type="button"
            className="min-h-11 border border-line px-3 text-sm md:hidden"
            aria-expanded={open}
            aria-controls="studio-nav"
            onClick={() => setOpen((value) => !value)}
          >
            Menu
          </button>
          <p className="hidden text-sm text-muted md:block">
            Operator console over the live SQLite store
          </p>
          <p className="tabular font-mono text-xs text-muted">mock · R0 · deny by default</p>
        </header>
        <main id="main" className="min-w-0 flex-1 px-4 py-6 md:px-8 md:py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
