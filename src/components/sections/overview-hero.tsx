"use client";

import { motion } from "framer-motion";

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  animate: { opacity: 1, y: 0 },
};

export function OverviewHero() {
  return (
    <section className="panel panel-glow relative overflow-hidden px-6 py-14 md:px-12 md:py-20">
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          background:
            "radial-gradient(60% 80% at 80% 10%, rgba(56,189,248,0.15), transparent), radial-gradient(40% 60% at 10% 90%, rgba(244,63,94,0.1), transparent)",
        }}
      />
      <motion.div {...fadeUp} transition={{ duration: 0.6 }} className="relative max-w-3xl">
        <p className="mb-3 text-xs font-semibold uppercase tracking-[0.3em] text-sky-400">
          Intelligent Unmanned Level-Crossing Risk Monitor
        </p>
        <h1 className="text-4xl font-black leading-tight tracking-tight md:text-6xl">
          Railway-grade risk awareness,
          <span className="bg-gradient-to-r from-sky-300 to-blue-500 bg-clip-text text-transparent"> rendered in real-time 3D.</span>
        </h1>
        <p className="mt-5 max-w-2xl text-[15px] leading-relaxed text-[var(--muted)]">
          Sentinel Crossing fuses an on-device object detector, a deterministic risk engine and an interactive
          digital twin. Feed it your laptop webcam or any video file at any frame rate — inference is throttled
          independently of playback, so nothing lags, stutters or black-screens.
        </p>
        <div className="mt-8 grid max-w-lg grid-cols-3 gap-3">
          {[
            ["<12 ms", "frame budget overhead"],
            ["0 uploads", "all inference on-device"],
            ["60 fps", "target render loop"],
          ].map(([v, k]) => (
            <div key={k} className="rounded-xl border border-[var(--line)] bg-[var(--panel-2)] p-3">
              <p className="stat-num text-xl font-bold text-sky-300">{v}</p>
              <p className="mt-1 text-[11px] text-[var(--muted)]">{k}</p>
            </div>
          ))}
        </div>
      </motion.div>
    </section>
  );
}
