import { LiveMonitor } from "../../components/monitor/live-monitor";

export const metadata = { title: "Live Monitor — Sentinel Crossing" };

export default function LivePage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Live Monitor</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">
          On-device detection over webcam or video file. The danger-zone overlay and 3D twin update in real time.
        </p>
      </div>
      <LiveMonitor />
    </div>
  );
}
