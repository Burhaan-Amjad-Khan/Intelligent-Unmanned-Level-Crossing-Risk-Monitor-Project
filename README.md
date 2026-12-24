# Sentinel Crossing — 3D Level-Crossing Risk Monitor

**v4.0** — A professional, real-time browser-based risk monitor for unmanned railway level crossings. Rebuilt from the ground up as a **Next.js 15 + React 19** application with in-browser computer-vision detection and an interactive 3D digital twin.

> ⚠️ **Educational prototype.** This is a computer-vision research demo — **not** certified railway safety equipment. It is not connected to barriers, signals, trackside sensors, or train control, and must never be used to operate real railway infrastructure.

---

## Highlights

- **Lag-free in-browser detection** — object detection (TensorFlow.js COCO-SSD lite) runs entirely in the browser on a fixed ~11 Hz cadence, fully decoupled from video playback. A 60 fps webcam or a 15 fps clip both render at full frame rate.
- **True interactive 3D digital twin** — a three.js / React Three Fiber scene with rails, sleepers, a signal beacon, and an animated drop barrier that reacts to the live risk level. Detections are mirrored into the scene. Orbit and zoom freely.
- **Robust media layer** — explicit, human-readable errors for camera permission denied, no device, and device busy. Never a blank window.
- **Professional multi-page UI** — Overview, Live Monitor, Analytics, Alert Log, and About, in a dark operator-grade design.
- **Real backend** — Next.js Route Handlers with strict validation and an in-memory event store.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Framework | [Next.js 15](https://nextjs.org) (App Router) |
| UI | React 19, TypeScript (strict), Tailwind CSS v4 |
| 3D | three.js, `@react-three/fiber`, `@react-three/drei` |
| Detection | TensorFlow.js + COCO-SSD (`lite_mobilenet_v2`) |
| State | Zustand |
| Testing | Vitest |
| CI | GitHub Actions (Node 22) |

---

## Getting Started

### Prerequisites

- **Node.js ≥ 20** (Node 22 recommended — pinned in `.nvmrc`)
- npm ≥ 10

```bash
# Pin the correct Node version (optional but recommended)
nvm install
nvm use
```

### Install

```bash
npm install
```

### Run the dev server

```bash
npm run dev
```

Open **http://localhost:3000**.

> 🎥 **Webcam access requires `localhost` or HTTPS.** Modern browsers only grant camera access on secure contexts (localhost is treated as secure). If you reach the app via a raw IP like `http://192.168.x.x:3000`, the camera will be blocked — use `localhost`.

### Production build & serve

```bash
npm run build
npm start        # serves on http://localhost:3000
```

---

## Scripts

| Command | Description |
|---|---|
| `npm run dev` | Start the development server (hot reload) |
| `npm run build` | Create an optimized production build |
| `npm start` | Serve the production build |
| `npm run type-check` | Run the TypeScript compiler (`tsc --noEmit`) |
| `npm test` | Run the Vitest suite |
| `npm run lint` | *(add if a lint config is introduced)* |

---

## Architecture

```
src/
├── app/                    # Next.js App Router
│   ├── page.tsx            # Overview
│   ├── live/page.tsx       # Live Monitor (detection + 3D twin)
│   ├── analytics/page.tsx  # Analytics
│   ├── alerts/page.tsx     # Alert Log
│   ├── about/page.tsx      # About
│   └── api/
│       ├── events/route.ts # POST/GET/DELETE crossing events
│       ├── alerts/route.ts # Filter alerts by risk level
│       └── stats/route.ts  # Aggregated statistics
├── components/
│   ├── monitor/            # live-monitor, analytics-view, alert-log
│   ├── sections/           # overview-hero, feature-grid, twin-showcase
│   ├── three/              # crossing-twin (3D scene)
│   └── ui/                 # top-nav, risk-badge
└── lib/
    ├── detection/          # detector-pipeline, detector, media, store
    └── engine/             # types, risk-engine, tracker
```

### Detection pipeline

1. **Media** (`media.ts`) — acquires the webcam or a video file, normalises source metadata.
2. **Detector** (`detector.ts`) — lazily loads COCO-SSD and throttles inference to ~11 Hz.
3. **Tracker** (`tracker.ts`) — associates detections across frames into stable object tracks.
4. **Risk engine** (`risk-engine.ts`) — combines zone occupancy, approach speed, density, and dwell time into a graded `SAFE / CAUTION / DANGER / CRITICAL` score with a 0–100 value and a human-readable reason list.
5. **Store** (`store.ts`) — Zustand store holding source state, tracks, risk, fps, and events.

### API endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/events` | List recorded crossing events |
| `POST` | `/api/events` | Create an event (validates level, score 0–100, label/detail) |
| `DELETE` | `/api/events` | Clear all events |
| `GET` | `/api/alerts` | List alerts, optionally filtered by risk level |
| `GET` | `/api/stats` | Aggregated stats (total, avg score, by-level counts) |

---

## Testing

```bash
npm test
```

The suite covers the risk engine, centroid tracker, and API route handlers.

## CI

GitHub Actions runs on **Node 22** (`test-and-build` job):

```text
npm ci → npm run type-check → npm test → npm run build
```

---

## Troubleshooting — "It's not working on localhost"

The application is verified to run (all pages and API routes return HTTP 200 in both dev and production). If it doesn't start on your machine, the usual causes are:

| Symptom | Likely cause | Fix |
|---|---|---|
| `sh: next: command not found` | `node_modules` not installed, **or** wrong Node version | Run `npm install`; then `nvm use` / switch to **Node 22** |
| `Error: The engine "node" is incompatible` | Node too old | Use Node ≥ 20 (Node 22) |
| Blank page / camera error on `/live` | Reached via non-secure context (IP address) | Use `http://localhost:3000` |
| Detection never runs | Model weights download blocked (offline/firewall) | Allow outbound network to the TensorFlow.js model CDN |
| Port 3000 in use | Another process is listening | Run `npm run dev -- -p 5000` |
| UI renders but camera won't start | Browser permission denied | Allow camera permission in the address bar, retry |

---

## Safety Notice

This project is an **educational computer-vision prototype**. It is **not** certified railway safety equipment:

- Not connected to barriers, signals, trackside sensors, or train control.
- Risk scores prioritise operator attention; they are not accident probabilities.
- Never use this system to operate or make decisions about real railway infrastructure.

---

## License

Educational use only. See the repository for details.
