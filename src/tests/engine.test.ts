import { describe, it, expect } from "vitest";
import { ObjectTracker } from "../../lib/engine/tracker";
import { RiskEngine, DEMO_ZONE } from "../../lib/engine/risk-engine";
import { pointInPolygon, bboxFootPoint, DEFAULT_ENGINE_CONFIG } from "../../lib/engine/types";

const NOW = 10_000;

describe("pointInPolygon", () => {
  it("detects a point inside the demo zone", () => {
    expect(pointInPolygon(0.5, 0.6, DEMO_ZONE.polygon)).toBe(true);
  });
  it("rejects a point outside", () => {
    expect(pointInPolygon(0.02, 0.02, DEMO_ZONE.polygon)).toBe(false);
  });
});

describe("bboxFootPoint", () => {
  it("returns midpoint of bottom edge", () => {
    expect(bboxFootPoint([0, 0, 1, 1])).toEqual({ x: 0.5, y: 1 });
  });
});

describe("ObjectTracker", () => {
  it("assigns stable ids to nearby detections", () => {
    const t = new ObjectTracker();
    const a = t.update([{ label: "person", score: 0.9, bbox: [0.1, 0.1, 0.2, 0.4] }], NOW);
    const b = t.update([{ label: "person", score: 0.9, bbox: [0.11, 0.1, 0.2, 0.4] }], NOW + 33);
    expect(a).toHaveLength(1);
    expect(b[0].id).toBe(a[0].id);
  });

  it("separates different labels into different tracks", () => {
    const t = new ObjectTracker();
    const a = t.update([{ label: "person", score: 0.9, bbox: [0.1, 0.1, 0.2, 0.4] }], NOW);
    const b = t.update([{ label: "car", score: 0.9, bbox: [0.11, 0.1, 0.2, 0.4] }], NOW + 33);
    expect(b[0].id).not.toBe(a[0].id);
  });

  it("estimates velocity from frame deltas", () => {
    const t = new ObjectTracker();
    t.update([{ label: "person", score: 0.9, bbox: [0.1, 0.1, 0.2, 0.4] }], NOW);
    const b = t.update([{ label: "person", score: 0.9, bbox: [0.2, 0.1, 0.2, 0.4] }], NOW + 100);
    expect(b[0].velocity.vx).toBeGreaterThan(0);
  });

  it("drops stale tracks", () => {
    const t = new ObjectTracker();
    t.update([{ label: "person", score: 0.9, bbox: [0.1, 0.1, 0.2, 0.4] }], NOW);
    t.update([], NOW + 2000);
    expect(t.size).toBe(0);
  });
});

describe("RiskEngine", () => {
  const engine = new RiskEngine(DEMO_ZONE, DEFAULT_ENGINE_CONFIG);

  it("reports safe with no objects", () => {
    const r = engine.assess([], NOW);
    expect(r.level).toBe("safe");
    expect(r.objectsInZone).toBe(0);
  });

  it("escalates when an object occupies the zone", () => {
    const t = new ObjectTracker();
    const tracked = t.update([{ label: "person", score: 0.95, bbox: [0.4, 0.35, 0.2, 0.3] }], NOW);
    const r = engine.assess(tracked, NOW);
    expect(r.objectsInZone).toBe(1);
    expect(r.score).toBeGreaterThan(0);
    expect(["caution", "danger", "critical"]).toContain(r.level);
  });

  it("escalates to critical for fast dense dwell", () => {
    const engine2 = new RiskEngine(DEMO_ZONE, { ...DEFAULT_ENGINE_CONFIG, dwellThresholdMs: 100 });
    const tracked = [0, 1, 2].map((i) => ({
      id: `x${i}`,
      label: "person",
      score: 0.95,
      bbox: [0.3 + i * 0.15, 0.35, 0.2, 0.3] as [number, number, number, number],
      velocity: { vx: 0.9, vy: 0.4 },
      lastSeen: NOW,
      ageMs: 8000,
    }));
    const r = engine2.assess(tracked, NOW);
    expect(r.level).toBe("critical");
    expect(r.reasons.length).toBeGreaterThan(0);
  });

  it("ignores objects far outside the zone", () => {
    const t = new ObjectTracker();
    const tracked = t.update([{ label: "person", score: 0.95, bbox: [0.0, 0.0, 0.05, 0.05] }], NOW);
    const r = engine.assess(tracked, NOW);
    expect(r.objectsInZone).toBe(0);
    expect(r.level).toBe("safe");
  });
});
