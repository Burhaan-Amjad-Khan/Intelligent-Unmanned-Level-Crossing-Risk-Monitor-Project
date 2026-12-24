import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sentinel Crossing — Intelligent Unmanned Level Crossing Risk Monitor",
  description:
    "AI-powered digital twin and risk monitoring for unmanned railway level crossings: live video detection, 3D twin, simulation, analytics and alerting.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
