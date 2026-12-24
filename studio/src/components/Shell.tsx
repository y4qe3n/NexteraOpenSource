"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import FadeContent from "@/components/react-bits/FadeContent";
import { LaterIcon, MenuIcon, NAV_ICONS } from "@/components/icons";
import { Separator } from "@/components/ui/separator";
import { prefersReducedMotion } from "@/lib/motion";

gsap.registerPlugin(useGSAP);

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
  const Icon = NAV_ICONS[href as keyof typeof NAV_ICONS] ?? LaterIcon;
  return (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={`mx-2 flex min-h-11 items-center gap-2.5 rounded-2xl px-3 text-sm transition-[background-color,color,box-shadow] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] ${
        active
          ? "bg-white/70 text-platinum shadow-[inset_0_1px_0_rgba(255,255,255,0.95),0_6px_16px_rgba(40,70,110,0.08)]"
          : "text-muted hover:bg-white/45 hover:text-platinum"
      }`}
    >
      <Icon />
      {label}
    </Link>
  );
}

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const shellRef = useRef<HTMLDivElement>(null);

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

  useGSAP(
    () => {
      if (prefersReducedMotion()) {
        return;
      }
      const orbs = gsap.utils.toArray<HTMLElement>(".studio-orb");
      orbs.forEach((orb, index) => {
        gsap.to(orb, {
          x: index % 2 === 0 ? 28 : -24,
          y: index === 1 ? 22 : -18,
          duration: 7 + index * 1.4,
          ease: "sine.inOut",
          yoyo: true,
          repeat: -1,
        });
      });
    },
    { scope: shellRef },
  );

  return (
    <div ref={shellRef} className="relative flex min-h-screen text-platinum">
      <div
        className="studio-orb left-[-8rem] top-[-6rem] h-72 w-72 bg-[#8ec5ff]"
        aria-hidden="true"
      />
      <div
        className="studio-orb right-[-5rem] top-24 h-64 w-64 bg-[#c9d8ff]"
        aria-hidden="true"
      />
      <div
        className="studio-orb bottom-[-6rem] left-1/3 h-72 w-72 bg-[#ddd4ff]"
        aria-hidden="true"
      />

      <aside
        id="studio-nav"
        className={`glass-strong fixed inset-y-3 left-3 z-30 flex w-60 shrink-0 flex-col rounded-[28px] transition-transform duration-200 ease-[cubic-bezier(0.23,1,0.32,1)] md:static md:m-3 md:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-[120%]"
        }`}
      >
        <div className="px-5 py-6">
          <p className="text-[11px] font-medium tracking-[0.22em] text-electric">
            Nextera
          </p>
          <p className="mt-1 text-xl font-medium tracking-[-0.03em]">Cortex Studio</p>
          <p className="mt-2 text-xs text-muted">Local mock runtime</p>
        </div>
        <Separator />
        <nav className="flex-1 overflow-y-auto py-3" aria-label="Studio">
          {PRIMARY.map((item) => (
            <NavLink key={item.href} {...item} onNavigate={() => setOpen(false)} />
          ))}
          <p className="mt-6 px-5 pb-2 text-xs text-muted">Not in this runtime</p>
          {LATER.map((item) => (
            <NavLink key={item.href} {...item} onNavigate={() => setOpen(false)} />
          ))}
        </nav>
        <Separator />
        <div className="px-5 py-4 text-xs text-muted">
          Spend stays at R0. Tools deny by default.
        </div>
      </aside>

      {open ? (
        <button
          type="button"
          className="fixed inset-0 z-20 bg-[#d7e4f4]/55 backdrop-blur-sm md:hidden"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col md:py-3 md:pr-3">
        <header className="glass mx-3 mt-3 flex items-center justify-between gap-3 px-4 py-3 md:mx-0 md:mt-0 md:px-6">
          <button
            type="button"
            className="glass-inset inline-flex min-h-11 items-center gap-2 px-3 text-sm md:hidden"
            aria-expanded={open}
            aria-controls="studio-nav"
            onClick={() => setOpen((value) => !value)}
          >
            <MenuIcon />
            Menu
          </button>
          <p className="hidden text-sm text-muted md:block">
            Operator console over the live SQLite store
          </p>
          <p className="tabular font-mono text-xs text-muted">mock · R0 · deny by default</p>
        </header>
        <main id="main" className="min-w-0 flex-1 px-4 py-6 md:px-6 md:py-7">
          <FadeContent key={pathname} trigger="mount" duration={0.32} blur={4} effect="focus">
            {children}
          </FadeContent>
        </main>
      </div>
    </div>
  );
}
