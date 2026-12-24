import { NextResponse } from "next/server";
import type { CrossingEvent, RiskLevel } from "../../../lib/engine/types";

interface Store { events: CrossingEvent[] }
declare global { var __sentinelStore: Store | undefined; }
const store: Store = (globalThis.__sentinelStore ??= { events: [] });

export async function GET() {
  const byLevel: Record<RiskLevel, number> = { safe: 0, caution: 0, danger: 0, critical: 0 };
  let scoreSum = 0;
  for (const e of store.events) { byLevel[e.level]++; scoreSum += e.score; }
  const count = store.events.length;
  return NextResponse.json({
    totalEvents: count,
    avgScore: count ? Math.round(scoreSum / count) : 0,
    byLevel,
    lastEventAt: count ? store.events[0].timestamp : null,
  });
}
