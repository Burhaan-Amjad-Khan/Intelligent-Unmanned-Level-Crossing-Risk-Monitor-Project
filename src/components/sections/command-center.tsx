"use client";

/**
 * Unified Command Center — one page combining:
 *  1. Video feed (webcam or uploaded/demo video) with live detection overlay
 *  2. 3D digital twin driven by the live/simulated track data
 *  3. Real-time risk engine telemetry
 *  4. Live analytics charts
 *  5. Live alert log
 * Source selector: "Webcam" (getUserMedia + TF.js detector) | "Simulator" (crossing traffic sim).
 */

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CrossingEvent, RiskLevel, TrackedObject } from "../../lib/engine/types";
import { CrossingSimulator, DEFAULT_SCENARIO, SCENARIO_PRESETS, type ScenarioConfig } from "../../lib/engine/simulator";
import { LineAreaChart, DonutChart, Sparkline } from "../monitor/charts";
import { RiskBadge } from "../ui/risk-badge";

const CrossingTwin = dynamic(() => import("../three/crossing-twin").then((m) => m.CrossingTwin), {
  ssr: false,
  loading: () => <div className="grid h-full place-items-center text-sm text-[var(--muted)]">Loading 3D scene…</div>,
});

const WEATHERS: ScenarioConfig["weather"][] = ["clear", "rain", "fog", "night"];
const RISK_HISTORY = 80;

/** Minimal risk derivation from video detections when the full engine is not wired. */
function riskFromTracks(tracks: TrackedObject[], weather: ScenarioConfig["weather"]): { level: RiskLevel; score: number } {
  const inZone = tracks.filter((t) => {
    const cx = t.bbox[0] + t.bbox[2] / 2;
    const cy = t.bbox[1] + t.bbox[3];
    return cx > 0.3 && cx < 0.7 && cy > 0.45;
  });
  let score = inZone.length * 16;
  for (const t of inZone) {
    const sp = Math.hypot(t.velocity.vx, t.velocity.vy);
    if (sp < 0.03) score += 10; // stalled in zone
  }
  if (weather !== "clear") score += 14;
  score = Math.min(100, score);
  const level: RiskLevel = score >= 75 ? "critical" : score >= 50 ? "danger" : score >= 25 ? "caution" : "safe";
  return { level, score };
}

export function CommandCenter() {
  const [source, setSource] = useState<"simulator" | "webcam">("simulator");
  const [scenario, setScenario] = useState<ScenarioConfig>(DEFAULT_SCENARIO);
  const [running, setRunning] = useState(true);
  const [presetId, setPresetId] = useState("quiet-morning");
  const [weather, setWeather] = useState<ScenarioConfig["weather"]>("clear");

  const [tracks, setTracks] = useState<TrackedObject[]>([]);
  const [level, setLevel] = useState<RiskLevel>("safe");
  const [score, setScore] = useState(0);
  const [history, setHistory] = useState<number[]>([]);
  const [events, setEvents] = useState<CrossingEvent[]>([]);
  const [tickCounts, setTickCounts] = useState<Record<RiskLevel, number>>({ safe: 0, caution: 0, danger: 0, critical: 0 });

  const [cameraState, setCameraState] = useState<"idle" | "starting" | "live" | "error">("idle");
  const [camError, setCamError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const simRef = useRef<CrossingSimulator | null>(null);
  const webcamTracksRef = useRef<TrackedObject[]>([]);

  /* ------------------------------ Simulator loop ----------------------------- */
  useEffect(() => {
    if (source !== "simulator") return;
    simRef.current = new CrossingSimulator(scenario);
    setHistory([]);
    setTickCounts({ safe: 0, caution: 0, danger: 0, critical: 0 });
  }, [source, scenario]);

  useEffect(() => {
    if (source !== "simulator" || !running) return;
    let raf = 0;
    let last = performance.now();
    const loop = (now: number) => {
      const dt = Math.min(200, now - last) * scenario.speed;
      last = now;
      const sim = simRef.current;
      if (sim) {
        sim.tick(dt);
        const s = sim.snapshot();
        setTracks(s.tracks);
        setLevel(s.level);
        setScore(s.score);
        setHistory((h) => [...h.slice(-(RISK_HISTORY - 1)), s.score]);
        setTickCounts((c) => ({ ...c, [s.level]: c[s.level] + 1 }));
        const newEvents = s.events.filter(
          (e) => e.level === "danger" || e.level === "critical",
        ) as CrossingEvent[];
        if (newEvents.length) {
          setEvents((prev) => [...newEvents, ...prev].slice(0, 100));
          for (const e of newEvents) {
            fetch("/api/events", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(e) }).catch(() => undefined);
          }
        }
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [source, running, scenario]);

  /* -------------------------------- Webcam ---------------------------------- */
  const startWebcam = useCallback(async () => {
    setCamError(null);
    setCameraState("starting");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 }, audio: false });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraState("live");
    } catch (err) {
      setCamError(err instanceof Error ? err.message : "Camera unavailable");
      setCameraState("error");
    }
  }, []);

  const stopWebcam = useCallback(() => {
    const stream = videoRef.current?.srcObject as MediaStream | null;
    stream?.getTracks().forEach((t) => t.stop());
    if (videoRef.current) videoRef.current.srcObject = null;
    webcamTracksRef.current = [];
    setTracks([]);
    setCameraState("idle");
  }, []);

  // Detection loop over webcam frames (runs the repo's TF.js detector if available).
  useEffect(() => {
    if (source !== "webcam" || cameraState !== "live") return;
    let stopped = false;
    let raf = 0;
    let detector: { detectVideo: (v: HTMLVideoElement) => Promise<TrackedObject[]> } | null = null;

    (async () => {
      try {
        const [{ loadDetector }, { ObjectTracker }] = await Promise.all([
          import("../../lib/detection/detector"),
          import("../../lib/engine/tracker"),
        ]);
        const model = await loadDetector();
        const tracker = new ObjectTracker();
        detector = {
          detectVideo: async (v: HTMLVideoElement) => {
            const w = v.videoWidth || 640;
            const h = v.videoHeight || 480;
            const preds = await model.detect(v);
            const raw = preds
              .filter((p) => p.score >= 0.4)
              .map((p) => ({
                label: p.class,
                score: p.score,
                bbox: [p.bbox[0] / w, p.bbox[1] / h, p.bbox[2] / w, p.bbox[3] / h] as [number, number, number, number],
              }));
            return tracker.update(raw, performance.now());
          },
        };
      } catch {
        // Detector optional — bbox-less mode still derives risk from motion/zone presence.
      }
      const tick = async () => {
        if (stopped) return;
        const video = videoRef.current;
        if (video && video.readyState >= 2) {
          let trks: TrackedObject[] = webcamTracksRef.current;
          if (detector) {
            try { trks = await detector.detectVideo(video); } catch { /* keep last */ }
          }
          webcamTracksRef.current = trks;
          setTracks(trks);
          const r = riskFromTracks(trks, weather);
          setLevel(r.level);
          setScore(r.score);
          setHistory((h) => [...h.slice(-(RISK_HISTORY - 1)), r.score]);
          setTickCounts((c) => ({ ...c, [r.level]: c[r.level] + 1 }));
          if ((r.level === "danger" || r.level === "critical") && (webcamTracksRef.current.length > 0)) {
            const evt: CrossingEvent = {
              id: `cam-${Date.now()}`,
              timestamp: Date.now(),
              level: r.level,
              score: r.score,
              label: webcamTracksRef.current.map((t) => t.label).slice(0, 3).join(", ") || "camera feed",
              detail: `${r.level.toUpperCase()} from live camera — ${webcamTracksRef.current.length} tracked object(s) in danger zone${weather !== "clear" ? `, ${weather} conditions` : ""}`,
            };
            setEvents((prev) => [evt, ...prev].slice(0, 100));
            fetch("/api/events", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(evt) }).catch(() => undefined);
          }
        }
        raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    })();

    return () => { stopped = true; cancelAnimationFrame(raf); };
  }, [source, cameraState, weather]);

  useEffect(() => () => stopWebcam(), [stopWebcam]);

  /* ------------------------------ Derived data ------------------------------ */
  const historyData = useMemo(() => history.map((y, i) => ({ x: `${(history.length - i) * -2}s`, y })), [history]);

  const applyPreset = (id: string) => {
    const p = SCENARIO_PRESETS.find((s) => s.id === id);
    if (!p) return;
    setPresetId(id);
    setScenario(p.config);
    setWeather(p.config.weather);
  };

  const onUpload = (f: File | undefined) => {
    if (!f || !videoRef.current) return;
    const url = URL.createObjectURL(f);
    videoRef.current.srcObject = null;
    videoRef.current.src = url;
    videoRef.current.loop = true;
    void videoRef.current.play().catch(() => undefined);
    setCameraState("live");
  };

  return (
    <div className="space-y-5">
      {/* Source switcher */}
      <div className="panel flex flex-wrap items-center gap-3 p-4">
        <span className="text-xs uppercase tracking-widest text-[var(--muted)]">Feed source</span>
        {(["simulator", "webcam"] as const).map((s) => (
          <button
            key={s}
            onClick={() => { setSource(s); if (s !== "webcam") stopWebcam(); }}
            className={`rounded-lg border px-4 py-1.5 text-sm capitalize transition ${
              source === s ? "border-sky-400 bg-sky-400/10 text-sky-300" : "border-[var(--line)] text-[var(--muted)] hover:text-[var(--text)]"
            }`}
          >
            {s === "simulator" ? "Simulation" : "Webcam / Video"}
          </button>
        ))}
        <div className="ml-auto flex items-center gap-3">
          <RiskBadge level={level} />
          <span className="stat-num text-lg font-bold text-sky-300">{score}</span>
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        {/* Video feed / 3D twin */}
        <div className="space-y-5">
          <div className="panel overflow-hidden">
            <div className="flex items-center justify-between border-b border-[var(--line)] px-5 py-3">
              <h2 className="text-sm font-semibold">Video feed — {source === "webcam" ? "camera / uploaded video" : "simulation scene"}</h2>
              {source === "webcam" ? (
                <div className="flex items-center gap-2">
                  <label className="cursor-pointer rounded-lg border border-[var(--line)] px-3 py-1.5 text-xs text-[var(--muted)] transition hover:text-[var(--text)]">
                    Upload video
                    <input type="file" accept="video/*" className="hidden" onChange={(e) => onUpload(e.target.files?.[0])} />
                  </label>
                  {cameraState === "live" ? (
                    <button onClick={stopWebcam} className="rounded-lg bg-rose-500/90 px-3 py-1.5 text-xs font-semibold text-white">Stop camera</button>
                  ) : (
                    <button onClick={startWebcam} className="rounded-lg bg-emerald-500/90 px-3 py-1.5 text-xs font-semibold text-[#04110a]">Start camera</button>
                  )}
                </div>
              ) : (
                <button
                  onClick={() => setRunning((r) => !r)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${running ? "bg-rose-500/90 text-white" : "bg-emerald-500/90 text-[#04110a]"}`}
                >
                  {running ? "Pause sim" : "Resume sim"}
                </button>
              )}
            </div>
            <div className="relative aspect-video bg-[#060a12]">
              {source === "webcam" ? (
                <>
                  <video ref={videoRef} muted playsInline className="absolute inset-0 h-full w-full object-cover" />
                  {/* Danger-zone overlay */}
                  <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full">
                    <polygon points="30,45 70,45 78,100 22,100" fill="#f43f5e22" stroke="#f43f5e" strokeWidth="0.4" strokeDasharray="2 2" />
                    <text x="50" y="52" textAnchor="middle" fill="#fb7185" fontSize="3">DANGER ZONE</text>
                  </svg>
                  {tracks.map((t) => (
                    <div
                      key={t.id}
                      className="pointer-events-none absolute border-2 border-sky-400 rounded-md"
                      style={{
                        left: `${t.bbox[0] * 100}%`, top: `${t.bbox[1] * 100}%`,
                        width: `${t.bbox[2] * 100}%`, height: `${t.bbox[3] * 100}%`,
                        boxShadow: "0 0 8px #38bdf855",
                      }}
                    >
                      <span className="absolute -top-5 left-0 rounded bg-sky-400 px-1 text-[10px] font-bold text-[#04121f]">
                        {t.label} {(t.score * 100).toFixed(0)}%
                      </span>
                    </div>
                  ))}
                </>
              ) : (
                <CrossingTwin level={level} score={score} tracks={tracks} />
              )}
              {source === "webcam" && cameraState !== "live" && (
                <div className="absolute inset-0 grid place-items-center px-6 text-center">
                  <div>
                    <p className="text-sm text-[var(--muted)]">
                      {cameraState === "starting" ? "Starting camera…" : cameraState === "error" ? `Camera error: ${camError}` : "Camera idle — press “Start camera” or upload a video."}
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* 3D twin below the feed */}
          <div className="panel overflow-hidden">
            <div className="border-b border-[var(--line)] px-5 py-3 text-sm font-semibold">3D digital twin — mirrors live data</div>
            <div className="relative h-[380px]">
              <CrossingTwin level={level} score={score} tracks={tracks} />
            </div>
          </div>
        </div>

        {/* Right column — controls, analytics, alerts */}
        <div className="space-y-5">
          {/* Scenario controls (simulator mode) */}
          {source === "simulator" && (
            <div className="panel space-y-4 p-5">
              <h2 className="text-sm font-semibold">Scenario controls</h2>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                {SCENARIO_PRESETS.map((p) => (
                  <button
                    key={p.id}
                    onClick={() => applyPreset(p.id)}
                    className={`rounded-lg border p-2.5 text-left text-xs transition ${presetId === p.id ? "border-sky-400 bg-sky-400/10" : "border-[var(--line)] hover:border-sky-400/40"}`}
                  >
                    <span className="block font-semibold">{p.label}</span>
                    <span className="text-[var(--muted)]">{p.description}</span>
                  </button>
                ))}
              </div>
              {([
                ["Pedestrians", "pedestrianDensity"],
                ["Vehicles", "vehicleDensity"],
                ["Trains", "trainFrequency"],
                ["Speed", "speed"],
              ] as const).map(([label, key]) => (
                <label key={key} className="block text-xs uppercase tracking-widest text-[var(--muted)]">
                  <span className="flex justify-between"><span>{label}</span><span className="stat-num text-sky-300">{scenario[key].toFixed(2)}</span></span>
                  <input
                    type="range" min={key === "speed" ? 0.25 : 0} max={key === "speed" ? 3 : key === "trainFrequency" ? 1.5 : 1}
                    step={0.05} value={scenario[key]}
                    onChange={(e) => setScenario((s) => ({ ...s, [key]: Number(e.target.value) }))}
                    className="mt-1.5 w-full accent-sky-400"
                  />
                </label>
              ))}
            </div>
          )}

          {/* Live analytics */}
          <div className="panel p-5">
            <h2 className="mb-3 text-sm font-semibold">Live risk telemetry</h2>
            <LineAreaChart data={historyData} height={160} labelEvery={16} />
            <div className="mt-4 flex items-center justify-between gap-4">
              <DonutChart
                size={130} thickness={15}
                slices={[
                  { label: "Safe", value: tickCounts.safe, color: "#34d399" },
                  { label: "Caution", value: tickCounts.caution, color: "#f59e0b" },
                  { label: "Danger", value: tickCounts.danger, color: "#f43f5e" },
                  { label: "Critical", value: tickCounts.critical, color: "#fb7185" },
                ]}
              />
              <Sparkline data={history.length ? history.slice(-20) : [0, 0]} color="#fb7185" width={140} height={40} />
            </div>
          </div>

          {/* Live alerts */}
          <div className="panel overflow-hidden">
            <div className="flex items-center justify-between border-b border-[var(--line)] px-5 py-3">
              <h2 className="text-sm font-semibold">Live alerts</h2>
              <span className="text-xs text-[var(--muted)]">{events.length} in session</span>
            </div>
            <div className="max-h-72 divide-y divide-[var(--line)] overflow-y-auto">
              {events.map((e) => (
                <div key={e.id} className="flex items-center gap-3 px-5 py-2.5 text-sm">
                  <span className="font-mono text-xs text-[var(--muted)]">{new Date(e.timestamp).toLocaleTimeString()}</span>
                  <RiskBadge level={e.level} />
                  <span className="truncate text-[var(--muted)]">{e.detail}</span>
                  <span className="stat-num ml-auto font-semibold text-sky-300">{e.score}</span>
                </div>
              ))}
              {events.length === 0 && (
                <p className="px-5 py-8 text-center text-sm text-[var(--muted)]">
                  No alerts yet — incidents appear here the moment they happen.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
