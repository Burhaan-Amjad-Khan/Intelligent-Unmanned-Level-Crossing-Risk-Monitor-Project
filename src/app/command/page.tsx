import { TopNav } from "../../components/ui/top-nav";
import { CommandCenter } from "../../components/sections/command-center";

export const metadata = { title: "Command Center · Sentinel Crossing" };

export default function CommandPage() {
  return (
    <>
      <TopNav />
      <main className="mx-auto w-full max-w-[1600px] space-y-5 px-4 py-8 md:px-8">
        <header>
          <h1 className="text-xl font-bold tracking-tight">Command Center</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            One unified view — webcam/video feed with live detection overlay, 3D digital twin, scenario simulation,
            real-time analytics and live alerts, all together.
          </p>
        </header>
        <CommandCenter />
      </main>
    </>
  );
}
