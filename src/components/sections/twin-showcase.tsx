"use client";

import dynamic from "next/dynamic";

const CrossingTwin = dynamic(
  () => import("../three/crossing-twin").then((m) => m.CrossingTwin),
  { ssr: false, loading: () => <div className="grid h-full place-items-center text-sm text-[var(--muted)]">Loading 3D scene…</div> },
);

export function TwinShowcase() {
  return (
    <section className="panel overflow-hidden">
      <div className="flex items-center justify-between border-b border-[var(--line)] px-5 py-3">
        <h2 className="text-sm font-semibold">Digital twin preview</h2>
        <span className="text-xs text-[var(--muted)]">drag to orbit · scroll to zoom</span>
      </div>
      <div className="relative h-[460px]">
        <CrossingTwin level="safe" score={0} tracks={[]} />
      </div>
    </section>
  );
}
