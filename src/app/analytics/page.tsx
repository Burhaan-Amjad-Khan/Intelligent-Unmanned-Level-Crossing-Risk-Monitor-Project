import { AnalyticsView } from "../../components/monitor/analytics-view";

export const metadata = { title: "Analytics — Sentinel Crossing" };

export default function AnalyticsPage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Analytics</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">
          Aggregated risk history pulled from the event log API.
        </p>
      </div>
      <AnalyticsView />
    </div>
  );
}
