import { NextResponse } from "next/server";
import type { CrossingEvent } from "../../../lib/engine/types";

interface Store { events: CrossingEvent[] }
declare global { var __sentinelStore: Store | undefined; }

const store: Store = (globalThis.__sentinelStore ??= { events: [] });

const LEVELS = new Set(["safe", "caution", "danger", "critical"]);

export async function GET() {
  return NextResponse.json({ events: store.events });
}

export async function POST(request: Request) {
  let body: unknown;
  try { body = await request.json(); } catch { return NextResponse.json({ error: "invalid JSON" }, { status: 400 }); }
  const e = body as Partial<CrossingEvent> | null;
  if (!e || typeof e !== "object") return NextResponse.json({ error: "invalid body" }, { status: 400 });
  if (!LEVELS.has(String(e.level))) return NextResponse.json({ error: "invalid level" }, { status: 422 });
  if (typeof e.score !== "number" || e.score < 0 || e.score > 100)
    return NextResponse.json({ error: "score must be 0..100" }, { status: 422 });
  if (typeof e.label !== "string" || typeof e.detail !== "string")
    return NextResponse.json({ error: "label/detail required" }, { status: 422 });

  const event: CrossingEvent = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    timestamp: typeof e.timestamp === "number" ? e.timestamp : Date.now(),
    level: e.level as CrossingEvent["level"],
    score: Math.round(e.score),
    label: e.label,
    detail: e.detail,
  };
  store.events.unshift(event);
  if (store.events.length > 500) store.events.length = 500;
  return NextResponse.json({ event }, { status: 201 });
}

export async function DELETE() {
  store.events = [];
  return NextResponse.json({ ok: true });
}
