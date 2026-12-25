import { NextResponse } from "next/server";
import type { CrossingEvent } from "../../../lib/engine/types";

const g = globalThis as unknown as { __crossingEvents?: CrossingEvent[] };
if (!g.__crossingEvents) g.__crossingEvents = [];
const STORE = g.__crossingEvents;

export async function GET() {
  const alerts = STORE.filter((e) => e.level === "danger" || e.level === "critical");
  return NextResponse.json({ alerts, count: alerts.length });
}
