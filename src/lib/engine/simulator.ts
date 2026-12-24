/**
 * Real-time level-crossing traffic simulator.
 * Generates plausible actor traffic (pedestrians, vehicles, cattle, trains),
 * moves them across the crossing, computes risk per tick and emits CrossingEvents.
 * Zero external dependencies — deterministic seeded RNG for reproducible demos.
 */

import type { RiskLevel, TrackedObject } from "./types";

export interface ScenarioConfig {
  /** Fog / rain reduces visibility and increases caution weighting. */
  weather: "clear" | "fog" | "rain" | "night";
  /** Pedestrians spawned per minute. */
  pedestrianDensity: number; // 0..1
  /** Road vehicles spawned per minute. */
  vehicleDensity: number; // 0..1
  /** Train frequency multiplier 0 (none) .. 1.5 (rush). */
  trainFrequency: number; // 0..1.5
  /** Playback speed multiplier. */
  speed: number; // 0.25..3
}

export const DEFAULT_SCENARIO: ScenarioConfig = {
  weather: "clear",
  pedestrianDensity: 0.4,
  vehicleDensity: 0.5,
  trainFrequency: 0.6,
  speed: 1,
};

export interface SimEvent {
  id: string;
  timestamp: number;
  level: RiskLevel;
  score: number;
  label: string;
  detail: string;
}

interface Actor extends TrackedObject {
  kind: "person" | "vehicle" | "animal" | "train";
  dir: 1 | -1;
  lane: "track" | "road";
  dwellMs: number;
}

const ACTOR_SPECS: Record<Actor["kind"], { labels: string[]; speed: [number, number]; w: number; h: number }> = {
  person: { labels: ["person"], speed: [0.04, 0.09], w: 0.05, h: 0.12 },
  vehicle: { labels: ["car", "truck", "bus"], speed: [0.15, 0.35], w: 0.12, h: 0.08 },
  animal: { labels: ["dog", "cat"], speed: [0.05, 0.12], w: 0.06, h: 0.06 },
  train: { labels: ["train"], speed: [0.5, 0.8], w: 0.9, h: 0.14 },
};

/** Mulberry32 — small seeded PRNG so "Seed 42" always replays identically. */
function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const WEATHER_VISIBILITY: Record<ScenarioConfig["weather"], number> = {
  clear: 1, rain: 0.82, fog: 0.55, night: 0.7,
};

export class CrossingSimulator {
  private rand: () => number;
  private actors: Actor[] = [];
  private nextId = 0;
  private spawnAccum = { person: 0, vehicle: 0, animal: 0, train: 0 };
  private elapsedMs = 0;
  private nextTrainMs = 0;
  private trainOnTrack = false;
  events: SimEvent[] = [];
  riskScore = 0;
  riskLevel: RiskLevel = "safe";

  constructor(public scenario: ScenarioConfig, seed = 42) {
    this.rand = rng(seed);
    this.scheduleTrain();
  }

  private scheduleTrain() {
    const base = 45_000; // ~45s between trains at 1x
    this.nextTrainMs = this.elapsedMs + base / Math.max(0.05, this.scenario.trainFrequency) * (0.7 + this.rand() * 0.6);
  }

  private spawn(kind: Actor["kind"]) {
    const spec = ACTOR_SPECS[kind];
    const label = spec.labels[Math.floor(this.rand() * spec.labels.length)];
    const dir: 1 | -1 = this.rand() < 0.5 ? 1 : -1;
    const lane = kind === "train" ? "track" : this.rand() < 0.65 ? "road" : "track";
    const hesitant = this.rand() < 0.18; // some actors loiter near the tracks
    const speed = spec.speed[0] + this.rand() * (spec.speed[1] - spec.speed[0]);
    const y = lane === "track" ? 0.55 + this.rand() * 0.12 : 0.72 + this.rand() * 0.2;
    const actor: Actor = {
      id: `sim-${this.nextId++}`,
      label,
      kind,
      score: 0.6 + this.rand() * 0.4,
      bbox: [dir === 1 ? -spec.w : 1, y - spec.h / 2, spec.w, spec.h],
      velocity: { vx: dir * speed * WEATHER_VISIBILITY[this.scenario.weather], vy: 0 },
      lastSeen: 0,
      ageMs: 0,
      dir,
      lane,
      dwellMs: hesitant ? 2_500 + this.rand() * 6_000 : 0,
    };
    this.actors.push(actor);
  }

  /** Advance simulation by dtMs (already scaled by playback speed by the caller). */
  tick(dtMs: number) {
    this.elapsedMs += dtMs;
    const minutes = dtMs / 60_000;
    const dens = this.scenario;

    // Probabilistic spawning by density (per-minute rates).
    this.spawnAccum.person += dens.pedestrianDensity * 8 * minutes;
    this.spawnAccum.vehicle += dens.vehicleDensity * 10 * minutes;
    this.spawnAccum.animal += dens.pedestrianDensity * 1.2 * minutes;
    if (this.elapsedMs >= this.nextTrainMs) {
      this.spawnAccum.train += 1;
      this.trainOnTrack = true;
      this.scheduleTrain();
    }
    for (const k of ["person", "vehicle", "animal", "train"] as const) {
      while (this.spawnAccum[k] >= 1) { this.spawnAccum[k] -= 1; this.spawn(k); }
    }

    // Move actors; loitering actors stall inside the danger zone.
    for (const a of this.actors) {
      a.ageMs += dtMs;
      if (a.dwellMs > 0 && a.ageMs < a.dwellMs && Math.abs(a.bbox[0] + a.bbox[2] / 2 - 0.5) < 0.12) {
        a.velocity.vx *= 0.9; // hesitating
      }
      a.bbox[0] += a.velocity.vx * (dtMs / 1000);
    }
    if (this.trainOnTrack) {
      const train = this.actors.find((a) => a.kind === "train");
      if (!train || train.bbox[0] > 1.2 || train.bbox[0] < -1.4) this.trainOnTrack = false;
    }
    this.actors = this.actors.filter((a) => a.bbox[0] < 1.3 && a.bbox[0] > -1.5);

    this.assessRisk();
    this.emitEvents();
  }

  private inDangerZone(a: Actor): boolean {
    const cx = a.bbox[0] + a.bbox[2] / 2;
    return a.lane === "track" ? Math.abs(cx - 0.5) < 0.18 : Math.abs(cx - 0.5) < 0.14;
  }

  private assessRisk() {
    const vis = WEATHER_VISIBILITY[this.scenario.weather];
    let score = 0;
    const reasons: string[] = [];
    let inZone = 0;

    for (const a of this.actors) {
      if (!this.inDangerZone(a)) continue;
      inZone++;
      if (a.kind === "train") score += 30;
      else if (a.kind === "person") score += 18;
      else if (a.kind === "animal") score += 12;
      else score += 8;
      if (a.dwellMs > 0 && a.ageMs > a.dwellMs * 0.6) { score += 8; }
    }
    if (inZone >= 3) { score += (inZone - 2) * 6; }
    if (this.scenario.weather !== "clear") { score += (1 - vis) * 22; reasons.push(`Low visibility (${this.scenario.weather})`); }
    if (this.trainOnTrack) reasons.push("Train approaching/on crossing");
    if (inZone > 0) reasons.push(`${inZone} object${inZone > 1 ? "s" : ""} in danger zone`);

    this.riskScore = Math.min(100, Math.round(score));
    this.riskLevel =
      this.riskScore >= 75 ? "critical" :
      this.riskScore >= 50 ? "danger" :
      this.riskScore >= 25 ? "caution" : "safe";
  }

  private emitEvents() {
    const prev = this.events[this.events.length - 1];
    const changed = !prev || prev.level !== this.riskLevel;
    if (changed && (this.riskLevel === "danger" || this.riskLevel === "critical")) {
      const top = this.actors.filter((a) => this.inDangerZone(a)).map((a) => a.label);
      this.events.push({
        id: `evt-${this.nextId++}`,
        timestamp: Date.now(),
        level: this.riskLevel,
        score: this.riskScore,
        label: top.slice(0, 3).join(", ") || "crossing",
        detail:
          `${this.riskLevel === "critical" ? "CRITICAL" : "DANGER"}: breach at crossing — ` +
          `${top.length ? top.join(", ") : "objects"} inside zone` +
          (this.trainOnTrack ? ", train on approach" : "") +
          (this.scenario.weather !== "clear" ? `, visibility ${Math.round(WEATHER_VISIBILITY[this.scenario.weather] * 100)}%` : ""),
      });
      if (this.events.length > 500) this.events.shift();
    }
  }

  /** Snapshot for the 3D twin + UI. */
  snapshot(): { tracks: TrackedObject[]; level: RiskLevel; score: number; events: SimEvent[] } {
    return {
      tracks: this.actors.map(({ kind: _k, dir: _d, lane: _l, dwellMs: _w, ...t }) => t),
      level: this.riskLevel,
      score: this.riskScore,
      events: this.events,
    };
  }
}

/** Human-friendly scenario presets for the Simulation Studio UI. */
export const SCENARIO_PRESETS: Array<{ id: string; label: string; description: string; config: ScenarioConfig }> = [
  { id: "quiet-morning", label: "Quiet Morning", description: "Light traffic, clear visibility", config: { ...DEFAULT_SCENARIO, pedestrianDensity: 0.2, vehicleDensity: 0.3, trainFrequency: 0.4 } },
  { id: "rush-hour", label: "Rush Hour", description: "Heavy vehicles, frequent trains", config: { ...DEFAULT_SCENARIO, pedestrianDensity: 0.7, vehicleDensity: 0.9, trainFrequency: 1.2 } },
  { id: "fog-hazard", label: "Fog Hazard", description: "Dense fog, school children crossing", config: { ...DEFAULT_SCENARIO, weather: "fog", pedestrianDensity: 0.8, vehicleDensity: 0.4, trainFrequency: 0.8 } },
  { id: "cattle-storm", label: "Cattle & Storm", description: "Livestock on tracks during rain", config: { ...DEFAULT_SCENARIO, weather: "rain", pedestrianDensity: 0.25, vehicleDensity: 0.35, trainFrequency: 0.7 } },
  { id: "night-emergency", label: "Night Emergency", description: "Low visibility, stalled vehicle", config: { ...DEFAULT_SCENARIO, weather: "night", pedestrianDensity: 0.35, vehicleDensity: 0.5, trainFrequency: 1.0 } },
];
