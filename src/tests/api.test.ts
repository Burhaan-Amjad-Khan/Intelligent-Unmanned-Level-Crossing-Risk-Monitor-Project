import { describe, it, expect, beforeEach } from "vitest";
import { GET as getEvents, POST as postEvent, DELETE as clearEvents } from "../app/api/events/route";
import { GET as getAlerts } from "../app/api/alerts/route";
import { GET as getStats } from "../app/api/stats/route";

const jsonReq = (body: unknown) =>
  new Request("http://localhost/api/events", {
    method: "POST",
    body: JSON.stringify(body),
    headers: { "content-type": "application/json" },
  });

const validEvent = {
  level: "danger",
  score: 72,
  label: "person",
  detail: "person inside track zone 3.0s",
};

describe("events API", () => {
  beforeEach(async () => {
    await clearEvents();
  });

  it("rejects invalid JSON", async () => {
    const res = await postEvent(new Request("http://x", { method: "POST", body: "not-json" }));
    expect(res.status).toBe(400);
  });

  it("rejects invalid level and score", async () => {
    expect((await postEvent(jsonReq({ ...validEvent, level: "banana" }))).status).toBe(422);
    expect((await postEvent(jsonReq({ ...validEvent, score: 300 }))).status).toBe(422);
  });

  it("stores and lists a valid event", async () => {
    const post = await postEvent(jsonReq(validEvent));
    expect(post.status).toBe(201);
    const list = await getEvents();
    const data = await list.json();
    expect(data.events).toHaveLength(1);
    expect(data.events[0].level).toBe("danger");
  });

  it("alerts endpoint filters to danger+critical", async () => {
    await postEvent(jsonReq(validEvent));
    await postEvent(jsonReq({ ...validEvent, level: "safe", score: 5 }));
    const alerts = await (await getAlerts()).json();
    expect(alerts.count).toBe(1);
  });

  it("stats aggregates counts and average", async () => {
    await postEvent(jsonReq(validEvent));
    await postEvent(jsonReq({ ...validEvent, level: "critical", score: 90 }));
    const stats = await (await getStats()).json();
    expect(stats.totalEvents).toBe(2);
    expect(stats.avgScore).toBe(81);
    expect(stats.byLevel.danger).toBe(1);
    expect(stats.byLevel.critical).toBe(1);
  });
});
