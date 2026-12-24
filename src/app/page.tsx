import Link from "next/link";
import { OverviewHero } from "../components/sections/overview-hero";
import { FeatureGrid } from "../components/sections/feature-grid";
import { TwinShowcase } from "../components/sections/twin-showcase";

export default function OverviewPage() {
  return (
    <div className="space-y-10">
      <OverviewHero />
      <FeatureGrid />
      <TwinShowcase />
      <section className="panel flex flex-col items-center gap-4 p-10 text-center">
        <h2 className="text-2xl font-bold tracking-tight">Ready to monitor a crossing?</h2>
        <p className="max-w-xl text-sm text-[var(--muted)]">
          Launch the live monitor to run on-device detection over your webcam or any video file, or explore the
          analytics and alert history pages.
        </p>
        <Link
          href="/live"
          className="rounded-lg bg-sky-500 px-6 py-3 text-sm font-semibold text-[#04121d] transition hover:bg-sky-400"
        >
          Open Live Monitor →
        </Link>
      </section>
    </div>
  );
}
