# Sentinel Crossing — 3D Level-Crossing Risk Monitor

**v4.0** — complete rebuild of the Intelligent Unmanned Level-Crossing Risk Monitor as a fast, professional 3D web application.

## What changed vs. the old Python/Streamlit build

- **No more lag or black screens.** Detection runs **entirely in the browser** (TensorFlow.js COCO-SSD lite) on a fixed inference cadence (~11 Hz), fully decoupled from video playback — a 60 fps webcam or a 15 fps clip both render at full frame rate.
- **True 3D digital twin** (three.js / React Three Fiber): realistic crossing scene with signal beacon, animated drop barrier and live detections mirrored into the scene. Orbit/zoom interactively.
- **Webcam + any video file** handled by a robust media layer with explicit permission/device errors — never a blank window.
- **Professional multi-page UI** (Overview / Live Monitor / Analytics / Alert Log / About) — dark, dense, operator-grade; nothing crowded on one page.
- **Backend** via Next.js Route Handlers (`/api/events`, `/api/alerts`, `/api/stats`) with strict validation and an in-memory event store.

## Run

```bash
npm install
npm run dev        # http://localhost:3000
```

## Verify

```bash
npm run type-check # tsc --noEmit
npm run test       # vitest — risk engine + tracker suites
npm run build      # production build
```

> Webcam access requires `localhost` or HTTPS.

## Safety notice

Educational computer-vision prototype. **Not** certified railway safety equipment; not connected to barriers, signals, trackside sensors or train control. Never deploy at a real level crossing.
