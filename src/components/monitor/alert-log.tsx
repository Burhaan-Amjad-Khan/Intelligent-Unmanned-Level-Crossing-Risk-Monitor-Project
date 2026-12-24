"use client";

import { useEffect, useState } from "react";
import type { CrossingEvent } from "../../lib/engine/types";
import { RiskBadge } from "../ui/risk-badge";

export function AlertLog() {
  const [events, setEvents] = useState<CrossingEvent[]>([]);

  useEffect(() => {
    fetch("/api/events")
      .then((r) => r.json())
      .then((d) => setEvents(d.events ?? []))
      .catch(() => undefined);
  }, []);

  return (
    <div className="panel overflow-hidden">
      <div className="flex items-center justify-between border-b border-[var(--line)] px-5 py-3">
        <span className="text-sm font-semibold">{events.length} recorded events</span>
        <button
          className="text-xs text-[var(--muted)] transition hover:text-rose-400"
          onClick={() => { fetch("/api/events", { method: "DELETE" }); setEvents([]); }}
        >
          Clear log
        </button>
      </div>
      <div className="divide-y divide-[var(--line)]">
        {events.map((e) => (
          <div key={e.id} className="flex items-center gap-4 px-5 py-3">
            <span className="font-mono text-xs text-[var(--muted)]">
              {new Date(e.timestamp).toLocaleTimeString()}
            </span>
            <RiskBadge level={e.level} />
            <span className="text-sm font-medium">{e.label}</span>
            <span className="flex-1 truncate text-sm text-[var(--muted)]">{e.detail}</span>
            <span className="stat-num text-sm font-semibold text-sky-300">{e.score}</span>
          </div>
        ))}
        {events.length === 0 && (
          <p className="px-5 py-10 text-center text-sm text-[var(--muted)]">
            No events yet. Run the live monitor — danger &amp; critical breaches are logged here.
          </p>
        )}
      </div>
    </div>
  );
}
