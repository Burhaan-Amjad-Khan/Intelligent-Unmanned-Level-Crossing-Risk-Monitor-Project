import { NextResponse } from "next/server";

/** Health check for the web app side of the project. */
export async function GET() {
  return NextResponse.json({ ok: true, service: "sentinel-crossing-web", time: new Date().toISOString() });
}
