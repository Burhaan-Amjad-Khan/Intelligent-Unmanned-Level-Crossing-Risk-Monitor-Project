"use client";

import { useEffect, useState } from "react";
import type { RiskLevel } from "../../lib/engine/types";

interface Stats {
  totalEvents: number;
  avgScore: number;
  byLevel: Record<RiskLevel, number>;
  lastEventAt: number | null;
}

const levelMeta: Array<{ key: RiskLevel; label: string; color: string }> = [
  { key: "safe", label: "Safe", color: "bg-emerald-400" },
  { key: "caution", label: "Caution", color: "bg-amber-400" },
  { key: "danger", label: "Danger", color: "bg-rose-500" },
  { key: "critical", label: "Critical", color: "bg-rose-400" },
];

export function AnalyticsView() {
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    fetch("/api/stats").then((r) => r.json()).then(setStats).catch(() => undefined);
  }, []);

  const max = stats ? Math.max(1, ...Object.values(stats.byLevel)) : 1;

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-3">
        {[
          ["Total events", stats?.totalEvents ?? 0],
          ["Average score", stats?.avgScore ?? 0],
          ["Last event", stats?.lastEventAt ? new Date(stats.lastEventAt).toLocaleTimeString() : "—"],
        ].map(([k, v]) => (
          <div key={String(k)} className="panel p-5">
            <p className="text-xs uppercase tracking-widest text-[var(--muted)]">{k}</p>
            <p className="stat-num mt-1 text-3xl font-bold text-sky-300">{v}</p>
          </div>
        ))}
      </div>
      <div className="panel p-6">
        <h2 className="mb-4 text-sm font-semibold">Events by level</h2>
        <div className="space-y-3">
          {levelMeta.map(({ key, label, color }) => (
            <div key={key} className="flex items-center gap-4">
              <span className="w-20 text-sm text-[var(--muted)]">{label}</span>
              <div className="h-3 flex-1 overflow-hidden rounded-full bg-[#1d2940]">
                <div
                  className={`h-full rounded-full ${color} transition-all`}
                  style={{ width: `${((stats?.byLevel[key] ?? 0) / max) * 100}%` }}
                />
              </div>
              <span className="stat-num w-10 text-right text-sm font-semibold">{stats?.byLevel[key] ?? 0}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
