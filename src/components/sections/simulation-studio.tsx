"use client";

/**
 * Simulation Studio — interactive scenario engine wired to the 3D digital twin.
 * Drive scenario presets, weather, densities and playback speed; watch the twin
 * react live and see risk telemetry + live charts update in real time.
 */

import dynamic from "next/dynamic";
import { useEffect, useMemo, useRef, useState } from "react";
import type { RiskLevel, TrackedObject } from "../../lib/engine/types";
import { CrossingSimulator, DEFAULT_SCENARIO, SCENARIO_PRESETS, type ScenarioConfig, type SimEvent } from "../../lib/engine/simulator";
import { LineAreaChart, DonutChart, Sparkline } from "../monitor/charts";
import { RiskBadge } from "../ui/risk-badge";

const CrossingTwin = dynamic(
  () => import("../three/crossing-twin").then((m) => m.CrossingTwin),
  { ssr: false, loading: () => <div className="grid h-full place-items-center text-sm text-[var(--muted)]">Loading 3D scene…</div> },
);

const WEATHERS: ScenarioConfig["weather"][] = ["clear", "rain", "fog", "night"];

const RISK_HISTORY = 60;

export function SimulationStudio() {
  const [scenario, setScenario] = useState<ScenarioConfig>(DEFAULT_SCENARIO);
  const [running, setRunning] = useState(true);
  const [presetId, setPresetId] = useState("quiet-morning");
  const [riskHistory, setRiskHistory] = useState<number[]>([]);
  const [counts, setCounts] = useState<Record<RiskLevel, number>>({ safe: 0, caution: 0, danger: 0, critical: 0 });
  const [fps, setFps] = useState(60);

  const simRef = useRef<CrossingSimulator | null>(null);
  const [snap, setSnap] = useState<{
    tracks: TrackedObject[];
    level: RiskLevel;
    score: number;
    events: SimEvent[];
  }>({ tracks: [], level: "safe", score: 0, events: [] });

  // Rebuild simulator whenever the scenario changes.
  useEffect(() => {
    simRef.current = new CrossingSimulator(scenario);
    setRiskHistory([]);
    setCounts({ safe: 0, caution: 0, danger: 0, critical: 0 });
  }, [scenario]);

  // Main loop — fixed 100ms sim ticks scaled by playback speed.
  useEffect(() => {
    if (!running) return;
    let raf = 0;
    let last = performance.now();
    let frames = 0, fpsT = last;

    const loop = (now: number) => {
      const dt = Math.min(200, now - last) * scenario.speed;
      last = now;
      const sim = simRef.current;
      if (sim) {
        sim.tick(dt);
        const s = sim.snapshot();
        setSnap(s);
        setRiskHistory((h) => [...h.slice(-(RISK_HISTORY - 1)), s.score]);
        setCounts((c) => ({ ...c, [s.level]: c[s.level] + 1 }));
        // Forward danger/critical events to the persistent alert log backend.
        for (const e of s.events) {
          if (e.level === "danger" || e.level === "critical") {
            fetch("/api/events", {
              method: "POST",
              headers: { "content-type": "application/json" },
              body: JSON.stringify(e),
            }).catch(() => undefined);
          }
        }
      }
      frames++;
      if (now - fpsT > 1000) { setFps(Math.round((frames * 1000) / (now - fpsT))); frames = 0; fpsT = now; }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [running, scenario]);

  const historyData = useMemo(
    () => riskHistory.map((y, i) => ({ x: `${Math.round((riskHistory.length - i) * -2)}s`, y })),
    [riskHistory],
  );

  const applyPreset = (id: string) => {
    const p = SCENARIO_PRESETS.find((s) => s.id === id);
    if (!p) return;
    setPresetId(id);
    setScenario(p.config);
  };

  return (
    <section className="space-y-5">
      {/* Presets */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {SCENARIO_PRESETS.map((p) => (
          <button
            key={p.id}
            onClick={() => applyPreset(p.id)}
            className={`panel p-4 text-left transition ${presetId === p.id ? "ring-2 ring-sky-400" : "hover:border-sky-400/40"}`}
          >
            <p className="text-sm font-semibold">{p.label}</p>
            <p className="mt-1 text-xs text-[var(--muted)]">{p.description}</p>
          </button>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.5fr_1fr]">
        {/* 3D twin driven by the simulator */}
        <div className="panel overflow-hidden">
          <div className="flex items-center justify-between border-b border-[var(--line)] px-5 py-3">
            <h2 className="text-sm font-semibold">Live 3D twin — simulation feed</h2>
            <div className="flex items-center gap-3">
              <RiskBadge level={snap.level} />
              <span className="stat-num text-sm font-semibold text-sky-300">{snap.score}</span>
            </div>
          </div>
          <div className="relative h-[440px]">
            <CrossingTwin level={snap.level} score={snap.score} tracks={snap.tracks} />
            <div className="absolute left-3 top-3 rounded-lg border border-[var(--line)] bg-[#05070ccc] px-3 py-2 text-xs text-[var(--muted)] backdrop-blur">
              {fps} fps · {snap.tracks.length} actors tracked
            </div>
          </div>
        </div>

        {/* Controls + telemetry */}
        <div className="space-y-5">
          <div className="panel space-y-4 p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Scenario controls</h2>
              <div className="flex gap-2">
                <button
                  onClick={() => setRunning((r) => !r)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${running ? "bg-rose-500/90 text-white" : "bg-emerald-500/90 text-[#04110a]"}`}
                >
                  {running ? "Pause" : "Resume"}
                </button>
                <button
                  onClick={() => setScenario((s) => ({ ...s }))}
                  className="rounded-lg border border-[var(--line)] px-3 py-1.5 text-xs text-[var(--muted)] transition hover:text-[var(--text)]"
                >
                  Reset
                </button>
              </div>
            </div>

            <label className="block text-xs uppercase tracking-widest text-[var(--muted)]">
              Weather
              <div className="mt-2 grid grid-cols-4 gap-1.5">
                {WEATHERS.map((w) => (
                  <button
                    key={w}
                    onClick={() => setScenario((s) => ({ ...s, weather: w }))}
                    className={`rounded-lg border px-2 py-1.5 text-xs capitalize transition ${
                      scenario.weather === w ? "border-sky-400 bg-sky-400/10 text-sky-300" : "border-[var(--line)] text-[var(--muted)] hover:text-[var(--text)]"
                    }`}
                  >
                    {w}
                  </button>
                ))}
              </div>
            </label>

            {([
              ["Pedestrian density", "pedestrianDensity"],
              ["Vehicle density", "vehicleDensity"],
              ["Train frequency", "trainFrequency"],
              ["Playback speed", "speed"],
            ] as const).map(([label, key]) => (
              <label key={key} className="block text-xs uppercase tracking-widest text-[var(--muted)]">
                <span className="flex justify-between"><span>{label}</span><span className="stat-num text-sky-300">{scenario[key].toFixed(2)}</span></span>
                <input
                  type="range" min={key === "speed" ? 0.25 : 0} max={key === "speed" ? 3 : key === "trainFrequency" ? 1.5 : 1}
                  step={0.05} value={scenario[key]}
                  onChange={(e) => setScenario((s) => ({ ...s, [key]: Number(e.target.value) }))}
                  className="mt-2 w-full accent-sky-400"
                />
              </label>
            ))}
          </div>

          <div className="panel p-5">
            <h2 className="mb-3 text-sm font-semibold">Risk score — last 2 minutes</h2>
            <LineAreaChart data={historyData} height={170} labelEvery={10} />
          </div>

          <div className="panel flex items-center justify-between p-5">
            <div>
              <h2 className="text-sm font-semibold">Tick distribution</h2>
              <p className="mt-1 text-xs text-[var(--muted)]">Share of time spent in each risk state</p>
            </div>
            <DonutChart
              size={140} thickness={16}
              slices={[
                { label: "Safe", value: counts.safe, color: "#34d399" },
                { label: "Caution", value: counts.caution, color: "#f59e0b" },
                { label: "Danger", value: counts.danger, color: "#f43f5e" },
                { label: "Critical", value: counts.critical, color: "#fb7185" },
              ]}
            />
          </div>
        </div>
      </div>

      {/* Live event ticker */}
      <div className="panel overflow-hidden">
        <div className="border-b border-[var(--line)] px-5 py-3 text-sm font-semibold">Live incident ticker</div>
        <div className="max-h-56 divide-y divide-[var(--line)] overflow-y-auto">
          {[...snap.events].reverse().slice(0, 25).map((e) => (
            <div key={e.id} className="flex items-center gap-4 px-5 py-2.5 text-sm">
              <span className="font-mono text-xs text-[var(--muted)]">{new Date(e.timestamp).toLocaleTimeString()}</span>
              <RiskBadge level={e.level} />
              <span className="truncate text-[var(--muted)]">{e.detail}</span>
              <span className="stat-num ml-auto font-semibold text-sky-300">{e.score}</span>
            </div>
          ))}
          {snap.events.length === 0 && (
            <p className="px-5 py-8 text-center text-sm text-[var(--muted)]">Running clean — no incidents yet in this scenario.</p>
          )}
        </div>
      </div>
    </section>
  );
}
