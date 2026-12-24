/** Domain model shared by the detector pipeline, risk engine, API and UI. */

export type RiskLevel = "safe" | "caution" | "danger" | "critical";

export interface TrackedObject {
  id: string;
  label: string;
  score: number;
  /** Normalised bounding box in [0..1] frame space: [x, y, w, h]. */
  bbox: [number, number, number, number];
  /** Estimated velocity in normalised frame units per second. */
  velocity: { vx: number; vy: number };
  lastSeen: number;
  ageMs: number;
}

export interface ZoneSpec {
  /** Polygon in normalised frame coordinates. */
  polygon: Array<{ x: number; y: number }>;
  /** Distance proxy 0 (track) .. 1 (far). */
  priority: number;
}

export interface RiskAssessment {
  level: RiskLevel;
  /** Continuous 0..100 risk score. */
  score: number;
  reasons: string[];
  objectsInZone: number;
  /** Seconds until the fastest object could exit the danger zone (estimate). */
  timeToClearSec: number | null;
}

export interface CrossingEvent {
  id: string;
  timestamp: number;
  level: RiskLevel;
  score: number;
  label: string;
  detail: string;
}

export interface EngineConfig {
  /** Score (0..100) contributions. */
  weights: { zone: number; speed: number; density: number; dwell: number };
  dwellThresholdMs: number;
  trackLabels: string[];
  dangerLabels: string[];
}

export const DEFAULT_ENGINE_CONFIG: EngineConfig = {
  weights: { zone: 55, speed: 12, density: 18, dwell: 15 },
  dwellThresholdMs: 2500,
  trackLabels: ["train", "car", "truck", "bus"],
  dangerLabels: ["person", "bicycle", "motorcycle", "car", "truck", "bus", "train", "dog", "cat"],
};

/** Midpoint of the bottom edge of a normalised bbox. */
export function bboxFootPoint(bbox: [number, number, number, number]): { x: number; y: number } {
  return { x: bbox[0] + bbox[2] / 2, y: bbox[1] + bbox[3] };
}

export function pointInPolygon(px: number, py: number, polygon: Array<{ x: number; y: number }>): boolean {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i].x, yi = polygon[i].y, xj = polygon[j].x, yj = polygon[j].y;
    const intersect = yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi + Number.EPSILON) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}
