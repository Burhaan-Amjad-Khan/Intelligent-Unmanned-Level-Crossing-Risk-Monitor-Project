import { TopNav } from "../../components/ui/top-nav";

export const metadata = { title: "About · Sentinel Crossing" };

export default function AboutPage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-5 px-4 py-8 md:px-8">
        <header>
          <h1 className="text-xl font-bold tracking-tight">About</h1>
        </header>
        <div className="panel space-y-4 p-6 text-sm leading-relaxed text-[var(--muted)]">
          <p>
            <strong className="text-[var(--text)]">Sentinel Crossing</strong> is an intelligent unmanned level-crossing risk
            monitor: computer-vision detection (TensorFlow.js), a weighted risk engine, a live 3D digital twin,
            scenario simulation, real-time analytics and an alert console — built as a Next.js 15 + React 19 application.
          </p>
          <ul className="list-inside list-disc space-y-1">
            <li>Live Monitor — webcam/detection pipeline driving the risk engine in real time.</li>
            <li>Command Center — video feed + twin + simulation + analytics + alerts in one view.</li>
            <li>Analytics — incident charts: distribution, activity, histogram, heatmap.</li>
            <li>Alert Log — filterable, searchable incident console with live refresh.</li>
          </ul>
        </div>
      </main>
    </>
  );
}
