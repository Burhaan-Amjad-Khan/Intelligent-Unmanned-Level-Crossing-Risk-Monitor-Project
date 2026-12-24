import { NextResponse } from "next/server";
import type { CrossingEvent } from "../../../../lib/engine/types";

/**
 * In-memory event store for the current dev session.
 * A single global survives Next.js dev-module reloads so logs persist across HMR.
 */
const g = globalThis as unknown as { __crossingEvents?: CrossingEvent[] };
if (!g.__crossingEvents) g.__crossingEvents = [];
const STORE = g.__crossingEvents;

export async function GET() {
  return NextResponse.json({ events: STORE });
}

export async function POST(req: Request) {
  try {
    const body = (await req.json()) as Partial<CrossingEvent>;
    if (!body || typeof body !== "object") {
      return NextResponse.json({ error: "invalid body" }, { status: 400 });
    }
    const event: CrossingEvent = {
      id: body.id ?? `evt-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      timestamp: typeof body.timestamp === "number" ? body.timestamp : Date.now(),
      level: (body.level ?? "danger") as CrossingEvent["level"],
      score: typeof body.score === "number" ? Math.round(body.score) : 0,
      label: body.label ?? "unknown",
      detail: body.detail ?? "",
    };
    STORE.push(event);
    if (STORE.length > 1000) STORE.splice(0, STORE.length - 1000);
    return NextResponse.json({ ok: true, id: event.id }, { status: 201 });
  } catch {
    return NextResponse.json({ error: "bad request" }, { status: 400 });
  }
}

export async function DELETE() {
  STORE.length = 0;
  return NextResponse.json({ ok: true });
}
