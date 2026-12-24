import { NextResponse } from "next/server";
import type { CrossingEvent } from "../../../lib/engine/types";

interface Store { events: CrossingEvent[] }
declare global { var __sentinelStore: Store | undefined; }
const store: Store = (globalThis.__sentinelStore ??= { events: [] });

export async function GET() {
  const alerts = store.events.filter((e) => e.level === "danger" || e.level === "critical");
  return NextResponse.json({ alerts, count: alerts.length });
}
