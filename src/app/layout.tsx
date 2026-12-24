import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { TopNav } from "../components/ui/top-nav";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: "Sentinel Crossing — 3D Level-Crossing Risk Monitor",
  description:
    "Real-time camera-based risk awareness for unmanned railway level crossings with an interactive 3D digital twin.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${mono.variable}`}>
      <body className="min-h-screen antialiased">
        <TopNav />
        <main className="mx-auto w-full max-w-[1600px] px-4 pb-16 pt-6 md:px-8">{children}</main>
        <footer className="border-t border-[var(--line)] py-6 text-center text-xs text-[var(--muted)]">
          Sentinel Crossing v4.0 · Educational prototype — not certified railway safety equipment
        </footer>
      </body>
    </html>
  );
}
