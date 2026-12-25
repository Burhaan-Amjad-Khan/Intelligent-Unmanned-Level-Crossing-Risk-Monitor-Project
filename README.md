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

## Getting Started (Step-by-Step Local Setup)

Follow these exact steps to run the app on your own machine at **http://localhost:3000**.

### 1. Prerequisites

- **Node.js ≥ 20** (Node 22 LTS recommended) and **npm ≥ 10**
- **Git** (to clone the repository)

Check your installed versions in a terminal:

```bash
node --version
npm --version
```

If `node` or `npm` is missing, or Node is below `v20`:
- **Windows:** Download **Node.js 22 LTS** from https://nodejs.org, run the installer with default options, then **close and reopen** your terminal.
- **macOS:** `brew install node@22` (or use the `.pkg` installer from https://nodejs.org).
- **Linux (Ubuntu/Debian):** Install via `nvm install 22 && nvm use 22` or NodeSource.

> **Windows PowerShell note:** If PowerShell says `npm.ps1 cannot be loaded because running scripts is disabled`, either use **`npm.cmd`** instead of `npm` (e.g. `npm.cmd install`, `npm.cmd run dev`), or run in **Command Prompt (cmd)**, or allow local scripts once with:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 2. Clone the Repository

```bash
git clone https://github.com/Burhaan-Amjad-Khan/Intelligent-Unmanned-Level-Crossing-Risk-Monitor-Project.git
cd Intelligent-Unmanned-Level-Crossing-Risk-Monitor-Project
```

### 3. Install Dependencies

Inside the project folder (the folder containing `package.json`), run:

```bash
npm install
```

*(Or `npm ci` for an exact lockfile install. On Windows PowerShell with restricted scripts, use `npm.cmd install`.)*

### 4. Start the Local Server

**Development mode (hot reload):**

```bash
npm run dev
```

Wait until you see:

```text
✓ Ready in ...ms
- Local:        http://localhost:3000
```

**Production mode (optional, fastest performance):**

```bash
npm run build
npm start
```

### 5. Open in Your Browser

Visit **http://localhost:3000**

Available pages:
- **Overview:** `http://localhost:3000/`
- **Command Center:** `http://localhost:3000/command`
- **Live Monitor (Webcam / Video + 3D Twin):** `http://localhost:3000/live`
- **Simulation Studio:** `http://localhost:3000/simulation`
- **Analytics:** `http://localhost:3000/analytics`
- **Alert Log:** `http://localhost:3000/alerts`
- **About:** `http://localhost:3000/about`

> 🎥 **Webcam access requires `http://localhost:3000` (or HTTPS).** Do not use a raw LAN IP like `http://192.168.x.x:3000`, because browsers block camera permissions on non-localhost HTTP origins. If the camera doesn't start, click the lock/camera icon in the address bar, allow camera access, and refresh.

### 6. Stop the Server

Press **Ctrl + C** in the terminal where the server is running.

---

### Common install errors (and the exact fix)

| Error you see | Cause | Fix |
|---|---|---|
| `npm ERR! code EBADENGINE` / `npm ERR! engine Unsupported engine` | Node is too old (the project requires ≥ 20) | Do [Step 2](#step-2--install-or-upgrade-nodejs) to install Node 22, **reopen the terminal**, then `npm install` again |
| `sh: next: command not found` | Dependencies are not installed | Run `npm install` (or `npm ci`) first |
| `sh: next: command not found` even after `npm install` | Still using an old Node/npm | Verify with `node --version` and `npm --version`; install Node 22 and retry |
| `npm ERR! EACCES: permission denied` (Linux/macOS) | npm tried to write to a system-owned folder | Use nvm node `nvm install 22 && nvm use 22` (installs to your user dir, no `sudo`) |
| `npm ERR! EEXIST` / `ENOTEMPTY` | A partial/conflicting `node_modules` | Delete `node_modules` and `package-lock.json`, then `npm install` again |
| `npm ERR! code ENOENT` | You are not in the project folder, or files are missing | `cd` into the folder that contains `package.json` |

### Install commands (quick reference)

```bash
# 1. Verify
node --version && npm --version

# 2. (If Node < 20) install Node 22 — see "Step 2" above, then reopen the terminal

# 3. Install dependencies
npm install

# 4. Run the app
npm run dev
# open http://localhost:3000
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
│   ├── command/page.tsx    # Command Center
│   ├── live/page.tsx       # Live Monitor (detection + 3D twin)
│   ├── simulation/page.tsx # Simulation Studio
│   ├── analytics/page.tsx  # Analytics
│   ├── alerts/page.tsx     # Alert Log
│   ├── about/page.tsx      # About
│   └── api/
│       ├── events/route.ts # POST/GET/DELETE crossing events
│       ├── alerts/route.ts # Filter alerts to danger + critical
│       ├── stats/route.ts  # Aggregated statistics
│       └── health/route.ts # Health check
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
