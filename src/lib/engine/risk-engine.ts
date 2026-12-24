import {
  DEFAULT_ENGINE_CONFIG, bboxFootPoint, pointInPolygon,
  type EngineConfig, type RiskAssessment, type RiskLevel, type TrackedObject, type ZoneSpec,
} from "./types";

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/**
 * Deterministic risk engine: combines zone occupancy, approach speed,
 * object density and dwell time into a single graded score.
 */
export class RiskEngine {
  constructor(
    private readonly zone: ZoneSpec,
    private readonly config: EngineConfig = DEFAULT_ENGINE_CONFIG,
  ) {}

  assess(objects: TrackedObject[], now: number): RiskAssessment {
    const reasons: string[] = [];
    let objectsInZone = 0;
    let zoneScore = 0;
    let speedScore = 0;
    let dwellScore = 0;
    let fastest = 0;

    for (const obj of objects) {
      const foot = bboxFootPoint(obj.bbox);
      const inZone = pointInPolygon(foot.x, foot.y, this.zone.polygon);
      if (!inZone) continue;
      objectsInZone++;

      const speed = Math.hypot(obj.velocity.vx, obj.velocity.vy);
      fastest = Math.max(fastest, speed);
      zoneScore = Math.max(zoneScore, 1 - this.zone.priority * 0.4);

      if (obj.ageMs >= this.config.dwellThresholdMs) {
        dwellScore = Math.max(dwellScore, clamp01((obj.ageMs - this.config.dwellThresholdMs) / 6000));
        reasons.push(`${obj.label} stationary inside track zone ${(obj.ageMs / 1000).toFixed(1)}s`);
      }
    }

    if (objectsInZone > 0) reasons.push(`${objectsInZone} object(s) detected inside the danger zone`);
    if (fastest > 0.4) reasons.push("high approach velocity towards the crossing");

    const densityScore = clamp01(objectsInZone / 4);
    speedScore = clamp01(fastest / 1.2);

    const raw =
      zoneScore * this.config.weights.zone * (objectsInZone > 0 ? 1 : 0) +
      speedScore * this.config.weights.speed +
      densityScore * this.config.weights.density +
      dwellScore * this.config.weights.dwell;

    const score = Math.round(clamp01(raw / 100) * 100);
    const level = this.grade(score, objectsInZone);

    return {
      level,
      score,
      reasons,
      objectsInZone,
      timeToClearSec: fastest > 0.05 ? Math.round((1 / fastest) * 10) / 10 : null,
    };
  }

  private grade(score: number, inZone: number): RiskLevel {
    if (inZone === 0) return score > 25 ? "safe" : "safe";
    if (score >= 75) return "critical";
    if (score >= 45) return "danger";
    return "caution";
  }
}

export const DEMO_ZONE: ZoneSpec = {
  priority: 0.2,
  polygon: [
    { x: 0.18, y: 0.42 }, { x: 0.82, y: 0.42 },
    { x: 0.92, y: 0.72 }, { x: 0.08, y: 0.72 },
  ],
};
