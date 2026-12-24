import { cn } from "../../lib/cn";
import type { RiskLevel } from "../../lib/engine/types";

const styles: Record<RiskLevel, { bg: string; text: string; label: string }> = {
  safe: { bg: "bg-emerald-500/10 border-emerald-500/30", text: "text-emerald-400", label: "SAFE" },
  caution: { bg: "bg-amber-500/10 border-amber-500/30", text: "text-amber-400", label: "CAUTION" },
  danger: { bg: "bg-rose-500/10 border-rose-500/30", text: "text-rose-400", label: "DANGER" },
  critical: { bg: "bg-rose-600/20 border-rose-500/60", text: "text-rose-300", label: "CRITICAL" },
};

export function RiskBadge({ level, className }: { level: RiskLevel; className?: string }) {
  const s = styles[level];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold tracking-widest",
        s.bg,
        s.text,
        className,
      )}
    >
      <span className={cn("h-2 w-2 rounded-full", level === "safe" ? "bg-emerald-400" : level === "caution" ? "bg-amber-400" : "bg-rose-500 animate-pulse")} />
      {s.label}
    </span>
  );
}
