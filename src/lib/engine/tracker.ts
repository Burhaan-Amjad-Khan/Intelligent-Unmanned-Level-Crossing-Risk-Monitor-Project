import { bboxFootPoint, type TrackedObject } from "./types";

interface Match { id: string; cx: number; cy: number; score: number; label: string; lastSeen: number; born: number }

const MAX_MISSED_MS = 700;
const MAX_MATCH_DIST = 0.12;

/**
 * Lightweight IoU-centroid tracker. Keeps stable IDs across detector frames so
 * velocity estimation and dwell-time logic work at any source FPS.
 */
export class ObjectTracker {
  private tracks = new Map<string, Match>();
  private nextId = 0;
  private lastFrameTime = performance.now();

  update(
    detections: Array<{ label: string; score: number; bbox: [number, number, number, number] }>,
    now: number,
  ): TrackedObject[] {
    const dt = Math.max((now - this.lastFrameTime) / 1000, 1 / 240);
    this.lastFrameTime = now;

    const assigned = new Set<string>();
    const out: TrackedObject[] = [];

    for (const det of detections) {
      const cx = det.bbox[0] + det.bbox[2] / 2;
      const cy = det.bbox[1] + det.bbox[3] / 2;
      let bestId: string | null = null;
      let bestDist = MAX_MATCH_DIST;
      for (const [id, t] of this.tracks) {
        if (assigned.has(id) || t.label !== det.label) continue;
        const d = Math.hypot(t.cx - cx, t.cy - cy);
        if (d < bestDist) { bestDist = d; bestId = id; }
      }
      let id: string;
      let prev: Match | undefined;
      if (bestId) { id = bestId; prev = this.tracks.get(id); }
      else { id = `t${this.nextId++}`; }
      const vx = prev ? (cx - prev.cx) / dt : 0;
      const vy = prev ? (cy - prev.cy) / dt : 0;
      this.tracks.set(id, {
        id, cx, cy, score: det.score, label: det.label,
        lastSeen: now, born: prev?.born ?? now,
      });
      assigned.add(id);
      out.push({
        id, label: det.label, score: det.score, bbox: det.bbox,
        velocity: { vx, vy }, lastSeen: now, ageMs: now - (prev?.born ?? now),
      });
    }

    for (const [id, t] of this.tracks) {
      if (now - t.lastSeen > MAX_MISSED_MS) this.tracks.delete(id);
    }
    return out;
  }

  reset(): void { this.tracks.clear(); }

  get size(): number { return this.tracks.size; }
}

export { bboxFootPoint };
