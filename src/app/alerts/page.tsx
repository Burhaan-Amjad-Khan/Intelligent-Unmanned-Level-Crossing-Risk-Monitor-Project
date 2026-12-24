import { AlertLog } from "../../components/monitor/alert-log";

export const metadata = { title: "Alert Log — Sentinel Crossing" };

export default function AlertsPage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Alert Log</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Danger &amp; critical events recorded during monitoring sessions.</p>
      </div>
      <AlertLog />
    </div>
  );
}
