import { TopNav } from "../../components/ui/top-nav";
import { SimulationStudio } from "../../components/sections/simulation-studio";

export const metadata = { title: "Simulation Studio · Sentinel Crossing" };

export default function SimulationPage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-5 px-4 py-8 md:px-8">
        <header>
          <h1 className="text-xl font-bold tracking-tight">Simulation Studio</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            Drive realistic crossing scenarios — weather, traffic density, train frequency — and watch the 3D digital twin,
            risk engine and alert pipeline respond live.
          </p>
        </header>
        <SimulationStudio />
      </main>
    </>
  );
}
