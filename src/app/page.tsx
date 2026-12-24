import { TopNav } from "../components/ui/top-nav";
import { OverviewHero } from "../components/sections/overview-hero";
import { FeatureGrid } from "../components/sections/feature-grid";
import { TwinShowcase } from "../components/sections/twin-showcase";

export default function OverviewPage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-6 px-4 py-8 md:px-8">
        <OverviewHero />
        <TwinShowcase />
        <FeatureGrid />
      </main>
    </>
  );
}
