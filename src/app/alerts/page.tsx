import { TopNav } from "../../components/ui/top-nav";
import { AlertLog } from "../../components/monitor/alert-log";

export const metadata = { title: "Alert Log · Sentinel Crossing" };

export default function AlertsPage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-5 px-4 py-8 md:px-8">
        <header>
          <h1 className="text-xl font-bold tracking-tight">Alert Log</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            Every recorded danger and critical breach, with severity filtering, search and live refresh.
          </p>
        </header>
        <AlertLog />
      </main>
    </>
  );
}
