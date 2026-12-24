"use client";

/**
 * Analytics — professional charts suite over the recorded event stream.
 * KPI cards with sparklines · risk-level donut · 24h activity area chart ·
 * score-distribution histogram · day×hour heatmap.
 * Data: /api/events (list) with graceful fallback to /api/stats.
 */

import { useEffect, useMemo, useState } from "react";
import type { CrossingEvent, RiskLevel } from "../../lib/engine/types";
import { BarChart, DonutChart, Heatmap, LineAreaChart, Sparkline } from "../monitor/charts";

const LEVEL_COLOR: Record<RiskLevel, string> = {
  safe: "#34d399", caution: "#f59e0b", danger: "#f43f5e", critical: "#fb7185",
};

interface Stats {
  totalEvents: number;
  avgScore: number;
  byLevel: Record<RiskLevel, number>;
  lastEventAt: number | null;
}

const EMPTY_STATS: Stats = { totalEvents: 0, avgScore: 0, byLevel: { safe: 0, caution: 0, danger: 0, critical: 0 }, lastEventAt: null };

export function AnalyticsView() {
  const [events, setEvents] = useState<CrossingEvent[]>([]);
  const [stats, setStats] = useState<Stats>(EMPTY_STATS);

  useEffect(() => {
    fetch("/api/events").then((r) => r.json()).then((d) => setEvents(d.events ?? [])).catch(() => undefined);
    fetch("/api/stats").then((r) => r.json()).then((s) => setStats({ ...EMPTY_STATS, ...s })).catch(() => undefined);
  }, []);

  const byLevel = useMemo(() => {
    const c: Record<RiskLevel, number> = { safe: 0, caution: 0, danger: 0, critical: 0 };
    for (const e of events) c[e.level]++;
    // Merge with server stats when the event list is pruned.
    if (events.length === 0) return stats.byLevel;
    return c;
  }, [events, stats]);

  const avgScore = events.length
    ? Math.round(events.reduce((s, e) => s + e.score, 0) / events.length)
    : stats.avgScore;

  const total = events.length || stats.totalEvents;

  // 24h activity (2h buckets).
  const hourly = useMemo(() => {
    const now = Date.now();
    const buckets = new Array(12).fill(0);
    for (const e of events) {
      const hAgo = Math.floor((now - e.timestamp) / 3_600_000);
      if (hAgo < 24) buckets[11 - Math.floor(hAgo / 2)]++;
    }
    return buckets.map((y, i) => ({ x: `${(i * 2 - 24 + 24 + 24) % 24}h`, y }));
  }, [events]);

  // Score histogram (0-25, 25-50, 50-75, 75-100).
  const histogram = useMemo(() => {
    const b = [0, 0, 0, 0];
    for (const e of events) b[Math.min(3, Math.floor(e.score / 25))]++;
    return ["0-25", "25-50", "50-75", "75-100"].map((x, i) => ({ x, y: b[i] }));
  }, [events]);

  // Day-of-week × 4h-bucket heatmap.
  const heat = useMemo(() => {
    const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
    const m: number[][] = Array.from({ length: 7 }, () => new Array(6).fill(0));
    for (const e of events) {
      const d = new Date(e.timestamp);
      m[d.getDay()][Math.floor(d.getHours() / 4)]++;
    }
    return { m, days };
  }, [events]);

  // Rolling sparkline of the last 20 scores.
  const spark = useMemo(() => events.slice(0, 20).map((e) => e.score).reverse(), [events]);

  const kpis: Array<[string, string | number, string]> = [
    ["Total events", total, "recorded incidents"],
    ["Average score", avgScore, "mean risk 0–100"],
    ["High severity", byLevel.danger + byLevel.critical, "danger + critical"],
  ];

  return (
    <div className="space-y-5">
      {/* KPI row */}
      <div className="grid gap-4 sm:grid-cols-3">
        {kpis.map(([k, v, sub], i) => (
          <div key={k} className="panel flex items-center justify-between p-5">
            <div>
              <p className="text-xs uppercase tracking-widest text-[var(--muted)]">{k}</p>
              <p className="stat-num mt-1 text-3xl font-bold text-sky-300">{v}</p>
              <p className="mt-1 text-xs text-[var(--muted)]">{sub}</p>
            </div>
            <Sparkline data={spark.length ? spark : [0, 0]} color={["#38bdf8", "#a78bfa", "#fb7185"][i]} />
          </div>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        {/* Donut */}
        <div className="panel p-6">
          <h2 className="mb-4 text-sm font-semibold">Events by risk level</h2>
          <DonutChart
            slices={(Object.keys(byLevel) as RiskLevel[]).map((k) => ({
              label: k[0].toUpperCase() + k.slice(1),
              value: byLevel[k],
              color: LEVEL_COLOR[k],
            }))}
            centerLabel="EVENTS"
          />
        </div>

        {/* 24h activity */}
        <div className="panel p-6">
          <h2 className="mb-4 text-sm font-semibold">Incident activity — last 24 hours</h2>
          <LineAreaChart data={hourly} color="#38bdf8" unit="" labelEvery={2} />
        </div>

        {/* Histogram */}
        <div className="panel p-6">
          <h2 className="mb-4 text-sm font-semibold">Score distribution</h2>
          <BarChart data={histogram} color="#818cf8" height={190} />
        </div>

        {/* Heatmap */}
        <div className="panel p-6">
          <h2 className="mb-4 text-sm font-semibold">Incident heatmap — day × time</h2>
          <Heatmap matrix={heat.m} rows={heat.days} cols={["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"]} />
        </div>
      </div>
    </div>
  );
}
