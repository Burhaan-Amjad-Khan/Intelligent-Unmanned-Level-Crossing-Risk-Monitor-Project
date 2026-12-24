import { TopNav } from "../../components/ui/top-nav";
import { LiveMonitor } from "../../components/monitor/live-monitor";

export const metadata = { title: "Live Monitor · Sentinel Crossing" };

export default function LivePage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-5 px-4 py-8 md:px-8">
        <header>
          <h1 className="text-xl font-bold tracking-tight">Live Monitor</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            Real-time detection and risk assessment from the camera pipeline.
          </p>
        </header>
        <LiveMonitor />
      </main>
    </>
  );
}
