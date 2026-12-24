"use client";

/**
 * Alert Log — professional incident console.
 * Severity timeline strip, level filters, text search, auto-refresh,
 * expandable incident rows with severity meter and relative time.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import type { CrossingEvent, RiskLevel } from "../../lib/engine/types";
import { RiskBadge } from "../ui/risk-badge";
import { Sparkline } from "../monitor/charts";

const LEVEL_META: Record<RiskLevel, { color: string; bar: string }> = {
  safe: { color: "text-emerald-400", bar: "bg-emerald-400" },
  caution: { color: "text-amber-400", bar: "bg-amber-400" },
  danger: { color: "text-rose-500", bar: "bg-rose-500" },
  critical: { color: "text-rose-400", bar: "bg-rose-400" },
};

const FILTERS: Array<RiskLevel | "all"> = ["all", "critical", "danger", "caution", "safe"];

function relTime(ts: number, now: number): string {
  const d = Math.max(0, now - ts);
  if (d < 60_000) return `${Math.round(d / 1000)}s ago`;
  if (d < 3_600_000) return `${Math.round(d / 60_000)}m ago`;
  return `${Math.round(d / 3_600_000)}h ago`;
}

export function AlertLog() {
  const [events, setEvents] = useState<CrossingEvent[]>([]);
  const [filter, setFilter] = useState<RiskLevel | "all">("all");
  const [query, setQuery] = useState("");
  const [expanded, setExpanded] = useState<string | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const [auto, setAuto] = useState(true);

  const refresh = useCallback(() => {
    fetch("/api/events")
      .then((r) => r.json())
      .then((d) => setEvents(d.events ?? []))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    refresh();
    if (!auto) return;
    const t = setInterval(() => { refresh(); setNow(Date.now()); }, 5000);
    return () => clearInterval(t);
  }, [auto, refresh]);

  const counts = useMemo(() => {
    const c: Record<RiskLevel, number> = { safe: 0, caution: 0, danger: 0, critical: 0 };
    for (const e of events) c[e.level]++;
    return c;
  }, [events]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return events
      .filter((e) => filter === "all" || e.level === filter)
      .filter((e) => !q || e.label.toLowerCase().includes(q) || e.detail.toLowerCase().includes(q))
      .sort((a, b) => b.timestamp - a.timestamp);
  }, [events, filter, query]);

  // Severity timeline: last 40 events compressed into a strip.
  const timeline = useMemo(() => events.slice(0, 40).reverse().map((e) => e.score), [events]);

  return (
    <div className="space-y-4">
      {/* Summary strip */}
      <div className="grid gap-3 sm:grid-cols-4">
        {(Object.keys(counts) as RiskLevel[]).map((lvl) => (
          <button
            key={lvl}
            onClick={() => setFilter(filter === lvl ? "all" : lvl)}
            className={`panel p-4 text-left transition ${filter === lvl ? "ring-2 ring-sky-400" : "hover:border-[var(--accent)]/40"}`}
          >
            <p className={`text-xs font-semibold uppercase tracking-widest ${LEVEL_META[lvl].color}`}>{lvl}</p>
            <p className="stat-num mt-1 text-2xl font-bold">{counts[lvl]}</p>
          </button>
        ))}
      </div>

      <div className="panel overflow-hidden">
        {/* Severity timeline */}
        <div className="flex items-center gap-4 border-b border-[var(--line)] px-5 py-3">
          <span className="shrink-0 text-xs uppercase tracking-widest text-[var(--muted)]">Severity pulse</span>
          <Sparkline data={timeline.length ? timeline : [0]} color="#fb7185" width={280} height={30} />
          <span className="ml-auto text-xs text-[var(--muted)]">
            {filtered.length} of {events.length} shown
          </span>
        </div>

        {/* Toolbar */}
        <div className="flex flex-wrap items-center gap-2 border-b border-[var(--line)] px-5 py-3">
          {FILTERS.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`rounded-full border px-3 py-1 text-xs capitalize transition ${
                filter === f ? "border-sky-400 bg-sky-400/10 text-sky-300" : "border-[var(--line)] text-[var(--muted)] hover:text-[var(--text)]"
              }`}
            >
              {f}
            </button>
          ))}
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search incidents…"
            className="ml-auto w-48 rounded-lg border border-[var(--line)] bg-transparent px-3 py-1.5 text-xs outline-none placeholder:text-[var(--muted)] focus:border-sky-400"
          />
          <button
            onClick={() => setAuto((a) => !a)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${auto ? "bg-emerald-500/15 text-emerald-300" : "border border-[var(--line)] text-[var(--muted)]"}`}
          >
            {auto ? "● Live" : "Paused"}
          </button>
          <button
            className="text-xs text-[var(--muted)] transition hover:text-rose-400"
            onClick={() => { fetch("/api/events", { method: "DELETE" }); setEvents([]); }}
          >
            Clear log
          </button>
        </div>

        {/* Rows */}
        <div className="divide-y divide-[var(--line)]">
          {filtered.map((e) => {
            const open = expanded === e.id;
            const meta = LEVEL_META[e.level];
            return (
              <div key={e.id}>
                <button
                  onClick={() => setExpanded(open ? null : e.id)}
                  className="flex w-full items-center gap-4 px-5 py-3 text-left transition hover:bg-[var(--panel)]/60"
                >
                  <span className={`h-8 w-1 rounded-full ${meta.bar}`} aria-hidden />
                  <span className="w-24 shrink-0 font-mono text-xs text-[var(--muted)]">
                    {new Date(e.timestamp).toLocaleTimeString()}
                  </span>
                  <span className="hidden w-20 text-xs text-[var(--muted)] sm:block">{relTime(e.timestamp, now)}</span>
                  <RiskBadge level={e.level} />
                  <span className="text-sm font-medium">{e.label}</span>
                  <span className="flex-1 truncate text-sm text-[var(--muted)]">{e.detail}</span>
                  <span className="relative h-1.5 w-20 overflow-hidden rounded-full bg-[#1d2940]">
                    <span className={`absolute inset-y-0 left-0 rounded-full ${meta.bar}`} style={{ width: `${Math.min(100, e.score)}%` }} />
                  </span>
                  <span className="stat-num w-10 text-right text-sm font-semibold text-sky-300">{e.score}</span>
                  <span className={`text-xs text-[var(--muted)] transition-transform ${open ? "rotate-180" : ""}`}>▾</span>
                </button>
                {open && (
                  <div className="grid gap-4 border-t border-[var(--line)] bg-[var(--panel)]/40 px-5 py-4 text-sm sm:grid-cols-3">
                    <div>
                      <p className="text-xs uppercase tracking-widest text-[var(--muted)]">Event ID</p>
                      <p className="mt-1 font-mono text-xs">{e.id}</p>
                    </div>
                    <div>
                      <p className="text-xs uppercase tracking-widest text-[var(--muted)]">Full timestamp</p>
                      <p className="mt-1 font-mono text-xs">{new Date(e.timestamp).toISOString()}</p>
                    </div>
                    <div>
                      <p className="text-xs uppercase tracking-widest text-[var(--muted)]">Risk score</p>
                      <p className="stat-num mt-1 text-lg font-bold text-sky-300">{e.score} / 100</p>
                    </div>
                    <div className="sm:col-span-3">
                      <p className="text-xs uppercase tracking-widest text-[var(--muted)]">Narrative</p>
                      <p className="mt-1 leading-relaxed text-[var(--muted)]">{e.detail}</p>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
          {filtered.length === 0 && (
            <p className="px-5 py-10 text-center text-sm text-[var(--muted)]">
              No incidents match this view. Run the Live Monitor or Simulation Studio — danger &amp; critical breaches appear here in real time.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
