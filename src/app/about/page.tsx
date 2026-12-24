export const metadata = { title: "About — Sentinel Crossing" };

export default function AboutPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">About the system</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Architecture, safety notice and technical notes.</p>
      </div>
      <section className="panel p-6">
        <h2 className="text-sm font-semibold text-sky-300">Architecture</h2>
        <ul className="mt-3 space-y-2 text-sm leading-relaxed text-[var(--muted)]">
          <li><strong className="text-[var(--text)]">Frontend:</strong> Next.js 15 App Router, React 19, Tailwind CSS v4, framer-motion.</li>
          <li><strong className="text-[var(--text)]">3D:</strong> three.js via @react-three/fiber + drei — a physical level-crossing twin with an animated signal beacon and drop barrier.</li>
          <li><strong className="text-[var(--text)]">Detection:</strong> @tensorflow/tfjs + coco-ssd (lite_mobilenet_v2) executed entirely client-side; a scheduler throttles inference to ~11 Hz regardless of source FPS.</li>
          <li><strong className="text-[var(--text)]">Tracking &amp; risk:</strong> centroid tracker with velocity estimation feeds a deterministic weighted risk engine (zone occupancy, speed, density, dwell).</li>
          <li><strong className="text-[var(--text)]">Backend:</strong> Next.js Route Handlers with in-memory typed event store and strict validation for /api/events, /api/alerts and /api/stats.</li>
        </ul>
      </section>
      <section className="panel border-amber-500/30 bg-amber-500/5 p-6">
        <h2 className="text-sm font-semibold text-amber-300">Safety notice</h2>
        <p className="mt-2 text-sm leading-relaxed text-[var(--muted)]">
          This is an educational computer-vision prototype. It is not certified railway safety equipment, is not
          connected to barriers, signals, trackside sensors or train control, and must never be deployed at a real
          level crossing.
        </p>
      </section>
    </div>
  );
}
