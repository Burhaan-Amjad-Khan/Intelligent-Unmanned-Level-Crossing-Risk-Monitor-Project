import { NextResponse } from "next/server";
import type { RiskLevel } from "../../../../lib/engine/types";

const g = globalThis as unknown as { __crossingEvents?: Array<{ level: RiskLevel; score: number; timestamp: number }> };
if (!g.__crossingEvents) g.__crossingEvents = [];
const STORE = g.__crossingEvents;

export async function GET() {
  const totalEvents = STORE.length;
  const avgScore = totalEvents ? Math.round(STORE.reduce((s, e) => s + e.score, 0) / totalEvents) : 0;
  const byLevel: Record<RiskLevel, number> = { safe: 0, caution: 0, danger: 0, critical: 0 };
  for (const e of STORE) byLevel[e.level]++;
  const lastEventAt = totalEvents ? STORE[totalEvents - 1].timestamp : null;
  return NextResponse.json({ totalEvents, avgScore, byLevel, lastEventAt });
}
