const features = [
  {
    title: "On-device detection",
    body: "TensorFlow.js COCO-SSD (lite) runs fully in the browser — no video ever leaves the machine, no GPU server required.",
  },
  {
    title: "Any source, any FPS",
    body: "Webcams at 30/60fps or recorded clips at 15/24/25/30fps: a fixed inference cadence decouples AI throughput from playback speed.",
  },
  {
    title: "Deterministic risk engine",
    body: "Zone occupancy, approach velocity, density and dwell time combine into a graded SAFE → CRITICAL score with explainable reasons.",
  },
  {
    title: "Interactive 3D twin",
    body: "A real-time digital twin mirrors detections into the scene: the beacon colour and barrier respond to live risk level.",
  },
  {
    title: "Persistent event log",
    body: "Danger and critical events stream to a local API-backed log with timestamps, scores and human-readable causes.",
  },
  {
    title: "Built for operators",
    body: "Dark, dense, professional UI: keyboard navigable, reduced-motion aware, no cartoonish dashboards or clutter.",
  },
];

export function FeatureGrid() {
  return (
    <section>
      <h2 className="mb-5 text-lg font-bold tracking-tight">Engineering highlights</h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {features.map((f) => (
          <div key={f.title} className="panel p-5 transition-colors hover:border-sky-500/40">
            <h3 className="text-sm font-semibold text-sky-300">{f.title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-[var(--muted)]">{f.body}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
