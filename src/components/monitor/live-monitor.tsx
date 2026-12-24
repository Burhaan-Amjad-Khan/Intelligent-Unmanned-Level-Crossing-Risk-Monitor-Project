"use client";

import { useCallback, useEffect, useRef } from "react";
import { DetectionScheduler, openVideoFile, openWebcam, closeSource, FpsMeter } from "../../lib/detection/detector-pipeline";
import { ObjectTracker } from "../../lib/engine/tracker";
import { RiskEngine, DEMO_ZONE } from "../../lib/engine/risk-engine";
import { DEFAULT_ENGINE_CONFIG, type CrossingEvent, type RiskLevel } from "../../lib/engine/types";
import { useMonitor } from "../../lib/detection/store";
import { RiskBadge } from "../ui/risk-badge";
import { cn } from "../../lib/cn";

const LEVEL_EVENT_MIN: Record<RiskLevel, number> = { safe: 0, caution: 1, danger: 2, critical: 3 };

export function LiveMonitor() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const schedulerRef = useRef(new DetectionScheduler(90));
  const trackerRef = useRef(new ObjectTracker());
  const engineRef = useRef(new RiskEngine(DEMO_ZONE));
  const fpsRef = useRef(new FpsMeter());
  const lastLevelRef = useRef<RiskLevel>("safe");

  const { setSource, setFrame, pushEvent, source, risk, tracks, fps, detecting, setDetecting } = useMonitor();

  const start = useCallback(async () => {
    const v = videoRef.current;
    if (!v) return;
    setDetecting(true);
    trackerRef.current.reset();
    const state = await openWebcam(v);
    setSource(state);
  }, [setSource, setDetecting]);

  const onFile = useCallback(
    (file: File) => {
      const v = videoRef.current;
      if (!v) return;
      setDetecting(true);
      trackerRef.current.reset();
      setSource(openVideoFile(v, file));
    },
    [setSource, setDetecting],
  );

  const stop = useCallback(() => {
    const v = videoRef.current;
    if (v) closeSource(v);
    setDetecting(false);
    setSource({ kind: "none", width: 0, height: 0, fps: null, error: null });
    setFrame(null, [], 0);
  }, [setSource, setDetecting, setFrame]);

  // Single rAF loop: draws overlay every frame, schedules detection throttled to ~11 Hz.
  useEffect(() => {
    if (!detecting) return;
    let raf = 0;
    const loop = () => {
      const v = videoRef.current;
      const c = canvasRef.current;
      if (v && c && v.readyState >= 2) {
        const w = v.videoWidth || 640;
        const h = v.videoHeight || 480;
        if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
        const ctx = c.getContext("2d");
        if (ctx) {
          ctx.clearRect(0, 0, w, h);
          const dets = schedulerRef.current.current;
          for (const d of dets) {
            const [x, y, bw, bh] = [d.bbox[0] * w, d.bbox[1] * h, d.bbox[2] * w, d.bbox[3] * h];
            ctx.strokeStyle = "#38bdf8";
            ctx.lineWidth = 2;
            ctx.strokeRect(x, y, bw, bh);
            ctx.fillStyle = "rgba(5,7,12,0.75)";
            ctx.fillRect(x, y - 22, 8 * d.label.length + 40, 20);
            ctx.fillStyle = "#7dd3fc";
            ctx.font = "600 13px ui-monospace, monospace";
            ctx.fillText(`${d.label} ${(d.score * 100).toFixed(0)}%`, x + 6, y - 7);
          }
          // danger zone overlay
          ctx.beginPath();
          DEMO_ZONE.polygon.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x * w, p.y * h) : ctx.lineTo(p.x * w, p.y * h)));
          ctx.closePath();
          ctx.fillStyle = "rgba(244,63,94,0.12)";
          ctx.fill();
          ctx.strokeStyle = "rgba(244,63,94,0.7)";
          ctx.setLineDash([8, 6]);
          ctx.lineWidth = 2;
          ctx.stroke();
          ctx.setLineDash([]);
        }
        schedulerRef.current.maybeRun({ element: v, width: w, height: h }, (dets) => {
          const now = performance.now();
          const tracked = trackerRef.current.update(dets, now);
          const assessment = engineRef.current.assess(tracked, now);
          setFrame(assessment, tracked, fpsRef.current.tick(now));
          if (assessment.level !== lastLevelRef.current && LEVEL_EVENT_MIN[assessment.level] >= 2) {
            const ev: CrossingEvent = {
              id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
              timestamp: Date.now(),
              level: assessment.level,
              score: assessment.score,
              label: tracked.find((t) => t.ageMs > 0)?.label ?? "object",
              detail: assessment.reasons.join(" · ") || "Zone breach detected",
            };
            pushEvent(ev);
          }
          lastLevelRef.current = assessment.level;
        });
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [detecting, setFrame, pushEvent]);

  useEffect(() => () => { if (videoRef.current) closeSource(videoRef.current); }, []);

  return (
    <div className="grid gap-5 xl:grid-cols-[1fr_360px]">
      <section className="panel panel-glow overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] px-5 py-3">
          <div className="flex items-center gap-3">
            <RiskBadge level={risk?.level ?? "safe"} />
            <span className="text-xs text-[var(--muted)]">
              {source.kind === "webcam" && `Webcam ${source.width}×${source.height}${source.fps ? ` · ${source.fps}fps` : ""}`}
              {source.kind === "file" && "Video file (looped)"}
              {source.kind === "none" && "No source active"}
            </span>
          </div>
          <span className="font-mono text-xs text-[var(--muted)]">render {fps} fps</span>
        </div>
        <div className="relative aspect-video w-full bg-black scanline">
          <video ref={videoRef} playsInline muted className="absolute inset-0 h-full w-full object-contain" />
          <canvas ref={canvasRef} className="pointer-events-none absolute inset-0 h-full w-full object-contain" />
          {!detecting && (
            <div className="absolute inset-0 grid place-items-center bg-[#05070ccc] text-center">
              <div className="space-y-4 px-6">
                <p className="text-lg font-semibold">Monitor offline</p>
                <p className="max-w-md text-sm text-[var(--muted)]">
                  Start your webcam or load any video file — detection runs locally in your browser at a fixed
                  inference cadence, so 15fps or 60fps sources stay smooth.
                </p>
              </div>
            </div>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-3 px-5 py-4">
          <button
            onClick={start}
            disabled={detecting}
            className="rounded-lg bg-sky-500 px-5 py-2.5 text-sm font-semibold text-[#04121d] transition hover:bg-sky-400 disabled:opacity-40"
          >
            Start Webcam
          </button>
          <label
            className={cn(
              "cursor-pointer rounded-lg border border-[var(--line)] px-5 py-2.5 text-sm font-semibold transition hover:border-sky-500/60 hover:text-sky-300",
              detecting && "pointer-events-none opacity-50",
            )}
          >
            Load Video File
            <input
              type="file"
              accept="video/*"
              className="hidden"
              onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); }}
            />
          </label>
          <button
            onClick={stop}
            disabled={!detecting}
            className="rounded-lg border border-rose-500/40 px-5 py-2.5 text-sm font-semibold text-rose-400 transition hover:bg-rose-500/10 disabled:opacity-40"
          >
            Stop
          </button>
        </div>
      </section>

      <aside className="space-y-4">
        <div className="panel p-5">
          <p className="text-xs uppercase tracking-widest text-[var(--muted)]">Risk score</p>
          <p className="stat-num mt-1 text-5xl font-bold text-sky-300">{risk?.score ?? 0}</p>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-[#1d2940]">
            <div
              className="h-full rounded-full bg-gradient-to-r from-emerald-400 via-amber-400 to-rose-500 transition-all"
              style={{ width: `${risk?.score ?? 0}%` }}
            />
          </div>
          <ul className="mt-4 space-y-2 text-sm text-[var(--muted)]">
            {(risk?.reasons.length ? risk.reasons : ["No threats in the danger zone."]).map((r, i) => (
              <li key={i} className="flex gap-2"><span className="text-sky-400">▸</span>{r}</li>
            ))}
          </ul>
        </div>
        <div className="panel p-5">
          <p className="text-xs uppercase tracking-widest text-[var(--muted)]">Tracked objects</p>
          <p className="stat-num mt-1 text-4xl font-bold">{tracks.length}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {tracks.slice(0, 10).map((t) => (
              <span key={t.id} className="rounded-md border border-[var(--line)] bg-[var(--panel-2)] px-2 py-1 text-xs">
                {t.label} <span className="text-[var(--muted)]">{(t.score * 100).toFixed(0)}%</span>
              </span>
            ))}
            {tracks.length === 0 && <span className="text-sm text-[var(--muted)]">Nothing tracked yet.</span>}
          </div>
        </div>
        {source.error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
            {source.error}
          </div>
        )}
      </aside>
    </div>
  );
}
