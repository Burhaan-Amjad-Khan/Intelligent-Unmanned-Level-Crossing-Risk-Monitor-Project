import { TopNav } from "../../components/ui/top-nav";
import { AnalyticsView } from "../../components/monitor/analytics-view";

export const metadata = { title: "Analytics · Sentinel Crossing" };

export default function AnalyticsPage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-5 px-4 py-8 md:px-8">
        <header>
          <h1 className="text-xl font-bold tracking-tight">Analytics</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            Charts over the recorded incident stream: level distribution, 24-hour activity, score histogram and heatmap.
          </p>
        </header>
        <AnalyticsView />
      </main>
    </>
  );
}
