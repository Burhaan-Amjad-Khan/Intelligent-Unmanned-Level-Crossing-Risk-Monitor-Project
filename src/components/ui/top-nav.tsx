"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/", label: "Overview" },
  { href: "/command", label: "Command Center" },
  { href: "/live", label: "Live Monitor" },
  { href: "/analytics", label: "Analytics" },
  { href: "/alerts", label: "Alert Log" },
  { href: "/about", label: "About" },
];

export function TopNav() {
  const pathname = usePathname();
  return (
    <header className="sticky top-0 z-50 border-b border-[var(--line)] bg-[#05070cd9] backdrop-blur-xl">
      <div className="mx-auto flex h-16 w-full max-w-[1600px] items-center justify-between px-4 md:px-8">
        <Link href="/" className="flex items-center gap-3">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-gradient-to-br from-sky-400 to-blue-700 text-sm font-black text-[#05070c]">
            SC
          </span>
          <span className="leading-tight">
            <span className="block text-sm font-semibold tracking-tight">Sentinel Crossing</span>
            <span className="block text-[10px] uppercase tracking-[0.2em] text-[var(--muted)]">
              Level-Crossing Risk Monitor
            </span>
          </span>
        </Link>
        <nav className="hidden items-center gap-1 lg:flex">
          {links.map((l) => {
            const active = pathname === l.href;
            return (
              <Link
                key={l.href}
                href={l.href}
                className={`rounded-lg px-4 py-2 text-sm transition-colors ${
                  active
                    ? "bg-[var(--panel-2)] text-[var(--accent)]"
                    : "text-[var(--muted)] hover:bg-[var(--panel)] hover:text-[var(--text)]"
                }`}
              >
                {l.label}
              </Link>
            );
          })}
        </nav>
        <div className="flex items-center gap-2 lg:hidden">
          <MobileMenu />
        </div>
      </div>
    </header>
  );
}

function MobileMenu() {
  return (
    <details className="relative">
      <summary className="grid h-9 w-9 cursor-pointer list-none place-items-center rounded-lg border border-[var(--line)]">
        ☰
      </summary>
      <div className="absolute right-0 mt-2 w-44 rounded-xl border border-[var(--line)] bg-[var(--panel-2)] p-1 shadow-2xl">
        {links.map((l) => (
          <Link key={l.href} href={l.href} className="block rounded-lg px-3 py-2 text-sm text-[var(--muted)] hover:text-[var(--text)]">
            {l.label}
          </Link>
        ))}
      </div>
    </details>
  );
}
