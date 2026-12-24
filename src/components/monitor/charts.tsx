"use client";

/**
 * Dependency-free, animated, professional SVG chart set.
 * LineAreaChart · DonutChart · BarChart · Heatmap · Sparkline
 * All accept plain data, are responsive via viewBox, and animate on mount.
 */

import { useEffect, useRef, useState } from "react";

function useMounted() {
  const [m, setM] = useState(false);
  useEffect(() => { const t = requestAnimationFrame(() => setM(true)); return () => cancelAnimationFrame(t); }, []);
  return m;
}

export interface Point { x: string; y: number }

const uid = () => `g${Math.random().toString(36).slice(2, 9)}`;

/* ------------------------------- Area / Line ------------------------------ */

export function LineAreaChart({
  data, color = "#38bdf8", height = 220, unit = "", showGrid = true, labelEvery = 4,
}: {
  data: Point[]; color?: string; height?: number; unit?: string; showGrid?: boolean; labelEvery?: number;
}) {
  const mounted = useMounted();
  const gid = useRef(uid()).current;
  const W = 600, H = height, P = { l: 44, r: 12, t: 14, b: 28 };
  const maxY = Math.max(1, ...data.map((d) => d.y));
  const n = data.length;
  const px = (i: number) => P.l + (i / Math.max(1, n - 1)) * (W - P.l - P.r);
  const py = (v: number) => P.t + (1 - v / maxY) * (H - P.t - P.b);

  const line = data.map((d, i) => `${i === 0 ? "M" : "L"}${px(i)},${py(d.y)}`).join(" ");
  const area = `${line} L${px(n - 1)},${H - P.b} L${px(0)},${H - P.b} Z`;

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="time series chart">
      <defs>
        <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.45" />
          <stop offset="100%" stopColor={color} stopOpacity="0.02" />
        </linearGradient>
      </defs>
      {showGrid && [0, 0.25, 0.5, 0.75, 1].map((f) => (
        <g key={f}>
          <line x1={P.l} x2={W - P.r} y1={py(maxY * f)} y2={py(maxY * f)} stroke="#1d2940" strokeDasharray="3 5" />
          <text x={P.l - 8} y={py(maxY * f) + 4} textAnchor="end" className="fill-[#64748b]" fontSize="10">
            {Math.round(maxY * f)}{unit}
          </text>
        </g>
      ))}
      <path d={area} fill={`url(#${gid})`} opacity={mounted ? 1 : 0} style={{ transition: "opacity .8s" }} />
      <path
        d={line} fill="none" stroke={color} strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round"
        style={{
          strokeDasharray: 2400, strokeDashoffset: mounted ? 0 : 2400,
          transition: "stroke-dashoffset 1.2s ease-out",
          filter: `drop-shadow(0 0 6px ${color}55)`,
        }}
      />
      {data.map((d, i) =>
        i % labelEvery === 0 ? (
          <text key={i} x={px(i)} y={H - 8} textAnchor="middle" className="fill-[#64748b]" fontSize="10">
            {d.x}
          </text>
        ) : null,
      )}
      {mounted && data.map((d, i) => (
        <circle key={i} cx={px(i)} cy={py(d.y)} r="2.6" fill={color} opacity={i % labelEvery === 0 ? 1 : 0.5}>
          <title>{`${d.x}: ${d.y}${unit}`}</title>
        </circle>
      ))}
    </svg>
  );
}

/* --------------------------------- Donut --------------------------------- */

export interface Slice { label: string; value: number; color: string }

export function DonutChart({ slices, size = 200, thickness = 22, centerLabel }: {
  slices: Slice[]; size?: number; thickness?: number; centerLabel?: string;
}) {
  const mounted = useMounted();
  const total = Math.max(1, slices.reduce((s, d) => s + d.value, 0));
  const r = (size - thickness) / 2;
  const cx = size / 2, cy = size / 2;
  const C = 2 * Math.PI * r;
  let offset = 0;

  return (
    <div className="flex items-center gap-6">
      <svg viewBox={`0 0 ${size} ${size}`} width={size} height={size} role="img" aria-label="donut chart">
        <circle cx={cx} cy={cy} r={r} fill="none" stroke="#1d2940" strokeWidth={thickness} />
        {slices.map((s) => {
          const frac = s.value / total;
          const dash = `${frac * C} ${C}`;
          const el = (
            <circle
              key={s.label} cx={cx} cy={cy} r={r} fill="none" stroke={s.color} strokeWidth={thickness}
              strokeDasharray={dash} strokeDashoffset={-offset * C}
              transform={`rotate(-90 ${cx} ${cy})`} strokeLinecap="butt"
              style={{
                opacity: mounted ? 1 : 0,
                transition: `opacity .6s ${offset * 0.5}s, stroke-dashoffset .8s ${offset * 0.5}s`,
                filter: `drop-shadow(0 0 4px ${s.color}66)`,
              }}
            >
              <title>{`${s.label}: ${s.value}`}</title>
            </circle>
          );
          offset += frac;
          return el;
        })}
        <text x={cx} y={cy - 4} textAnchor="middle" className="fill-sky-300" fontSize="26" fontWeight="700">
          {total}
        </text>
        <text x={cx} y={cy + 16} textAnchor="middle" className="fill-[#64748b]" fontSize="10" letterSpacing="1">
          {centerLabel ?? "TOTAL"}
        </text>
      </svg>
      <ul className="space-y-2 text-sm">
        {slices.map((s) => (
          <li key={s.label} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: s.color, boxShadow: `0 0 6px ${s.color}` }} />
            <span className="text-[var(--muted)]">{s.label}</span>
            <span className="stat-num font-semibold">{s.value}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* --------------------------------- Bars ---------------------------------- */

export function BarChart({ data, color = "#818cf8", height = 200, unit = "" }: {
  data: Point[]; color?: string; height?: number; unit?: string;
}) {
  const mounted = useMounted();
  const W = 600, H = height, P = { l: 40, r: 10, t: 12, b: 26 };
  const maxY = Math.max(1, ...data.map((d) => d.y));
  const bw = ((W - P.l - P.r) / Math.max(1, data.length)) * 0.62;
  const step = (W - P.l - P.r) / Math.max(1, data.length);

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="bar chart">
      {[0, 0.5, 1].map((f) => (
        <line key={f} x1={P.l} x2={W - P.r} y1={P.t + (1 - f) * (H - P.t - P.b)} y2={P.t + (1 - f) * (H - P.t - P.b)} stroke="#1d2940" strokeDasharray="3 5" />
      ))}
      {data.map((d, i) => {
        const h = (d.y / maxY) * (H - P.t - P.b);
        return (
          <g key={i}>
            <rect
              x={P.l + i * step + (step - bw) / 2}
              y={mounted ? H - P.b - h : H - P.b}
              width={bw} height={mounted ? h : 0} rx="4" fill={color}
              style={{ transition: `y .7s ${i * 0.04}s, height .7s ${i * 0.04}s`, filter: `drop-shadow(0 0 4px ${color}44)` }}
            >
              <title>{`${d.x}: ${d.y}${unit}`}</title>
            </rect>
            <text x={P.l + i * step + step / 2} y={H - 8} textAnchor="middle" className="fill-[#64748b]" fontSize="10">{d.x}</text>
          </g>
        );
      })}
    </svg>
  );
}

/* -------------------------------- Heatmap -------------------------------- */

export function Heatmap({ matrix, rows, cols, colorLow = "#0ea5e9", colorHigh = "#f43f5e" }: {
  matrix: number[][]; rows: string[]; cols: string[]; colorLow?: string; colorHigh?: string;
}) {
  const mounted = useMounted();
  const max = Math.max(1, ...matrix.flat());
  const lerp = (t: number) => {
    const a = parseInt(colorLow.slice(1), 16), b = parseInt(colorHigh.slice(1), 16);
    const mix = (sa: number, sb: number) => Math.round(sa + (sb - sa) * t);
    return `rgb(${mix(a >> 16, b >> 16)},${mix((a >> 8) & 255, (b >> 8) & 255)},${mix(a & 255, b & 255)})`;
  };
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate" style={{ borderSpacing: 3 }}>
        <thead>
          <tr>
            <th />
            {cols.map((c) => <th key={c} className="pb-1 text-[10px] font-medium uppercase tracking-wider text-[var(--muted)]">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, ri) => (
            <tr key={ri}>
              <td className="pr-2 text-right text-[10px] uppercase tracking-wider text-[var(--muted)]">{rows[ri]}</td>
              {row.map((v, ci) => (
                <td key={ci} className="p-0">
                  <div
                    className="grid h-8 place-items-center rounded-md text-[10px] font-semibold text-white/85"
                    style={{
                      background: lerp(v / max),
                      opacity: mounted ? 1 : 0,
                      transition: `opacity .5s ${ri * 0.05 + ci * 0.02}s`,
                    }}
                    title={`${rows[ri]} · ${cols[ci]}: ${v}`}
                  >
                    {v || ""}
                  </div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ------------------------------- Sparkline ------------------------------- */

export function Sparkline({ data, color = "#38bdf8", width = 120, height = 34 }: {
  data: number[]; color?: string; width?: number; height?: number;
}) {
  const maxY = Math.max(1, ...data);
  const pts = data.map((v, i) => `${(i / Math.max(1, data.length - 1)) * width},${height - (v / maxY) * (height - 4) - 2}`).join(" ");
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width={width} height={height} aria-hidden>
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
}
