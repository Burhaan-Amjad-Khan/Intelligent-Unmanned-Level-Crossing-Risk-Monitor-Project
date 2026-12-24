"use client";
import { create } from "zustand";
import type { CrossingEvent, RiskAssessment, TrackedObject } from "../engine/types";
import type { SourceState } from "../detection/media";

interface MonitorStore {
  source: SourceState;
  risk: RiskAssessment | null;
  tracks: TrackedObject[];
  fps: number;
  detecting: boolean;
  events: CrossingEvent[];
  muted: boolean;
  setSource: (s: SourceState) => void;
  setFrame: (risk: RiskAssessment | null, tracks: TrackedObject[], fps: number) => void;
  setDetecting: (v: boolean) => void;
  pushEvent: (e: CrossingEvent) => void;
  clearEvents: () => void;
  toggleMute: () => void;
}

const MAX_EVENTS = 200;

export const useMonitor = create<MonitorStore>((set) => ({
  source: { kind: "none", width: 0, height: 0, fps: null, error: null },
  risk: null,
  tracks: [],
  fps: 0,
  detecting: false,
  events: [],
  muted: false,
  setSource: (source) => set({ source }),
  setFrame: (risk, tracks, fps) => set({ risk, tracks, fps }),
  setDetecting: (detecting) => set({ detecting }),
  pushEvent: (e) =>
    set((s) => ({ events: [e, ...s.events].slice(0, MAX_EVENTS) })),
  clearEvents: () => set({ events: [] }),
  toggleMute: () => set((s) => ({ muted: !s.muted })),
}));
