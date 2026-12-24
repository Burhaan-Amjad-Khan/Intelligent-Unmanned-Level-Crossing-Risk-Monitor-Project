# Intelligent Unmanned Level-Crossing Risk Monitor

**Project ID:** ISET_IP - 028 · **v2.2.0** · Camera-based risk awareness prototype for unmanned railway level crossings

![CI](https://github.com/Burhaan-Amjad-Khan/Intelligent-Unmanned-Level-Crossing-Risk-Monitor-Project/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![Lint](https://img.shields.io/badge/lint-ruff-informational)
![Tests](https://img.shields.io/badge/tests-144%20passing-brightgreen)
![License](https://img.shields.io/badge/use-educational%20only-orange)

> **Safety notice.** This is an educational computer-vision prototype. It is **not** certified railway
> safety equipment, is not connected to barriers, signals, trackside sensors or train control, and must
> never be used to operate railway infrastructure. Risk scores prioritise attention; they are not
> accident probabilities.

---

## Highlights

- **Predicts, not just reacts.** Every tracked road user's ground-point path is fitted with a
  velocity and projected 5 s ahead; anyone forecast to cross into the danger zone gets an amber
  **ETA arrow** on the video, a dedicated KPI and a +25 risk bump *before* it enters the zone.
- **Transparent risk engine.** SAFE / CAUTION / HIGH RISK with a 0–100 score and an explicit factor
  list — occupancy, dwell time, vulnerable road users, closing traffic and the approach input are
  all named on screen.
- **Three ways to draw the danger zone:** presets, normalized typed points, or **click the corners
  directly on a reference frame** with the interactive picker.
- **Operations-console UI (v2.1 mission console):** deep-space mission theme with blueprint grid,
  live IST/UTC instrument clock, HUD overlays on the video stage (LIVE/FPS/confidence/zone stamp),
  gauge risk card with threshold scale, KPI grid, object table with per-object ETA, and annotated-
  frame snapshot download.
- **Interactive 3D crossing digital twin (v2):** a metre-scale 3D scene with real infrastructure
  models — ballast, sleepers, rails, crossbuck sign, signal head whose lamps follow the live risk
  state, camera tower with field-of-view wedge, and **striped boom barriers that lower and raise
  with the risk state**. A schematic saffron locomotive rolls through whenever the approach feed
  is active, and every tracked road user is drawn as a class-shaped 3D body with motion trail and
  ETA ray. Four camera presets (Orbit / Trackside / Top-down / Driver POV); your view stays put
  across refreshes.
- **Session risk trace:** a live sparkline of the risk score with the caution (25) and high-risk
  (75) thresholds marked.
- **Smooth video, even 4K (v2.2):** uploads play at their true frame rate while analysis is
  capped at 12 fps and downscaled — heavy phone clips stay fluid on a laptop. A **built-in sample
  crossing clip** (bundled with the project) runs with one click, and if PyTorch is blocked on the
  machine (e.g. Windows Smart App Control, WinError 4551) the app **switches to OpenCV motion
  fallback analysis** instead of failing — always honestly labelled in the provenance panel.
- **Evidence trail:** SQLite events with filters (risk / source / approach input / free text), CSV
  export, a **generated PDF event report**, and analytics including events-by-hour, a dwell-time
  histogram and the with/without-approach split.
- **Runs anywhere:** demo scenes generate a complete crossing simulation with no camera, no video
  file and no model download; webcam and uploaded clips run genuine YOLO detection on a background
  thread.
- **Engineering quality:** 144 pytest cases, Ruff-clean, GitHub Actions CI on Python 3.11 & 3.12,
  rotating file logs, and honest labels separating simulated from real input.

## Architecture

```mermaid
flowchart LR
    subgraph sources["Video sources"]
        CAM["Webcam"]
        FILE["Uploaded clip (loops, paced to its FPS)"]
        DEMO["Demo scenes (SIMULATED)"]
    end

    subgraph worker["Background worker thread"]
        CAP["Frame capture"] --> DET["YOLO yolo11n detection"]
        DET --> TRK["IoU tracker + ground-point history"]
        TRK --> PRED["Trajectory projection (5 s ETA)"]
        PRED --> ZONE["Danger-zone polygon test + dwell timing"]
        ZONE --> RISK["Risk engine (SAFE / CAUTION / HIGH RISK + factors)"]
        RISK --> ANN["Annotated frame (boxes, zone, ETA arrows)"]
    end

    sources --> CAP
    ANN --> UI["Streamlit UI (snapshot reader)"]
    SENSOR["Arduino sensor node (optional)"] -->|"approach JSON @10 Hz"| RISK
    RISK --> DB[("SQLite events")]
    RISK --> ALARM["Rate-limited sound alert"]
    UI --> CHARTS["Plotly analytics + CSV / PDF export"]
    DB --> CHARTS
```

## What it does

- Detects **people, bicycles, cars, motorcycles, buses and trucks** with a pretrained YOLO model
  (`yolo11n`), restricted to classes that matter near a crossing.
- Tracks each road user across frames (stable IDs, IoU association), measures **dwell time**, and
  keeps each track's recent ground-point path.
- **Forecasts zone entries:** the fitted path is projected 5 s ahead; the earliest crossing becomes
  the object's ETA and is drawn as an amber arrow with the seconds to entry.
- Tests each road user against a **configurable polygon danger zone** using the bottom-centre
  (ground contact) point of its bounding box.
- Reports **SAFE / CAUTION / HIGH RISK** with an explicit list of contributing factors.
- Records risk states and zone entry/exit events in **SQLite**, with filters, search, CSV + PDF
  export and Plotly analytics.
- Plays an optional, rate-limited **audible warning** for HIGH RISK (mutable at any time).
- Optionally reads an **Arduino Nano approach-sensor node** (HC-SR04, two IR break-beam sensors,
  barrier switch, buzzer, three status LEDs) over USB serial and mirrors the risk state back to
  the hardware. See [hardware/README.md](hardware/README.md).
- Ships with **generated demo scenes** (traffic, stalled vehicle, pedestrian, simulated train
  approach, blocked crossing, recovery) so the full pipeline can be demonstrated with no camera,
  no video file and no model download.

## Provenance and honesty rules

| Input | Frames | Detections | Train approach |
| --- | --- | --- | --- |
| Demo scene | generated by OpenCV (labelled SIMULATED on every frame) | simulated ground truth | simulated, labelled |
| Webcam / uploaded video | real camera | genuine YOLO output | no feed unless the sensor node is connected |
| Webcam / uploaded video + sensor node | real camera | genuine YOLO output | hobby ultrasonic proximity switch, labelled HARDWARE SENSOR |

Simulated train approach is an input flag only. The app never claims to detect trains, predict
arrival times or read real railway data. ETA forecasts are linear projections in image space — a
visual aid, not a metric time-to-collision.

## Requirements

- Windows 10/11 (commands below), macOS or Linux
- Python **3.11+** (64-bit)
- 4 GB RAM minimum; no GPU required (CPU inference uses the nano model)
- Internet access on first live run to download `yolo11n.pt` (the demo scene needs no download)

## Quick start

The short version:

```bash
python -m venv .venv && .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py                            # opens http://localhost:8501
```

Even shorter: run `bash run.sh` (macOS/Linux) or double-click `run.bat` (Windows).
The **complete step-by-step localhost guide** — including the 2-minute tour, video
upload tips, the Arduino sensor option, data locations and a troubleshooting table —
lives in [LOCAL_SETUP.md](LOCAL_SETUP.md).

## Windows setup

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

The app opens at <http://localhost:8501>. macOS/Linux: use `python3 -m venv .venv` and
`source .venv/bin/activate`.

## Using the app

1. **Monitor** – pick a source in the sidebar:
   - *Demo scene (simulated)* starts immediately and is the recommended way to demonstrate.
   - *Video file* accepts MP4/AVI/MOV/MKV/WEBM, loops automatically and runs real YOLO detection.
   - *Webcam* opens the local camera by index (hidden on hosted runtimes).
2. Optional: under **Approach sensor · hardware**, tick *Use sensor for approach input*, choose the
   serial port and press **Connect sensor node**. The node then drives the approach input and its
   status LEDs and buzzer follow the risk state (setup: [hardware/README.md](hardware/README.md)).
3. Edit the **danger zone**: pick a preset, type normalized points
   (`0.30,0.40; 0.70,0.40; 0.90,0.94; 0.10,0.94`), or open *Pick points by clicking* and click the
   corners directly on the reference frame, then press **Apply zone**.
4. Press **Start**. The card on the right shows the level, score and the factors behind it; the
   object table lists every tracked road user with its zone state, dwell time and ETA; the caption
   under the video reports the measured frame rate; **Save frame (JPG)** downloads the annotated
   still. Below the stage, the **3D zone digital twin** mirrors the zone volume, rails and tracked
   road users live (drag to orbit, scroll to zoom), next to the session risk trace.
5. Open **Events & analytics** for stored events, filters, CSV + PDF export and charts.
6. Open **Project dossier** for the methodology, risk weights and limitations.

### Measured on this machine

| Check | Result |
| --- | --- |
| YOLO `yolo11n` inference, CPU, 640 px | ~90 ms per frame (~11 fps) once loaded; `load()` runs the warm-up inference so the first frame is not slow |
| Real detection on an uploaded clip | 4–5 road users per frame (bus 0.71, persons 0.80–0.86) with correct zone occupancy |
| Uploaded clip playback | paced to the clip's own FPS by skipping frames, so a 25 fps clip plays at real speed |
| Pipeline | background thread: capture → YOLO → tracking → prediction → risk; the page never waits for inference |
| Analysis rate | ~10 frames/s on this 2-core container with only the pipeline running, 2–4 frames/s while the browser preview also streams |
| Prediction overhead | least-squares fit + ≤25 polygon probes per object per frame — negligible (µs range) |
| UI refresh | 5 frames/s while running (0.2 s interval, 720 px JPEG inlined); idle pages do not tick at all |

These numbers are from the development container, not a benchmark of a target machine.

### Risk rules

| Situation | Level | Score |
| --- | --- | --- |
| Zone clear, no approach input, no closing traffic | SAFE | 0 |
| Road user moving towards the zone (ETA visible) | CAUTION | 25–40 |
| Approach input active, zone clear | CAUTION | 35 |
| 1–3 road users inside the zone | CAUTION | 45–55 |
| Sustained occupancy (4 s / 10 s / 20 s) | escalation | +5 / +15 / +30 |
| Vulnerable road user (person, bicycle, motorcycle) | escalation | +5 |
| Approach plus occupancy, or a 20 s+ blockage | HIGH RISK | 75–100 |

## Project structure

```
app.py                     Streamlit entry point (Monitor, History & analytics, About)
config/settings.py         paths, supported classes, zone presets, thresholds, version
config/logging_setup.py    rotating file + console logging
detection/detector.py      Ultralytics wrapper with readable failure messages
detection/object_tracker.py  IoU tracker with stable IDs, zone dwell state, ground-point history
detection/trajectory.py    velocity fit + time-to-zone (ETA) prediction
monitoring/danger_zone.py  polygon parsing, ground-point test, drawing, preview
monitoring/video_processor.py  detection → tracking → prediction → zone → risk → annotated frame
monitoring/camera.py       webcam/file capture with looping, wall-clock pacing and error messages
monitoring/stream_worker.py  background capture → detection thread the UI reads frames from
risk_engine/risk_calculator.py  transparent rule engine with factors
alerts/alarm.py            cooldown-protected system beep / browser tone
database/db_manager.py     SQLite event store (history, filters, summary, clear)
dashboard/components.py    operations-console UI building blocks
dashboard/styles.py        dark theme CSS
dashboard/charts.py        dwell histogram, events-by-hour, approach split
simulation/demo_feed.py    procedural demo scenes (simulated input)
hardware/serial_link.py                 Arduino JSON-line serial bridge (optional sensor node)
hardware/firmware/level_crossing_nano.ino  node firmware (HC-SR04, 2× IR, buzzer, LEDs, switch)
hardware/WIRING.md                      wiring guide: resistor values, pin map, bench tests
hardware/PROTOCOL.md                    serial protocol spec (mirrors serial_link.py)
tools/event_report.py      filtered-events PDF report (ReportLab)
tools/generate_report.py   renders PROJECT_REPORT.md to reports/project_report.pdf
tests/                     144 pytest cases (risk, prediction, zone, tracking, pipeline, demo,
                           camera, worker, hardware, database, alarm, PDF report, app smoke)
.github/workflows/ci.yml   Ruff + Pytest on Python 3.11/3.12 for every push and PR
```

## Tests and quality gates

```bat
pytest -q          :: 144 tests
ruff check .       :: lint clean
```

The suite covers the risk weights and levels (including the approaching-object factor), velocity
fitting and ETA prediction (towards/away/stationary/stale/short-horizon/invalid-polygon), zone
parsing and validation, ground-point membership, tracking IDs and expiry, zone entry/exit
transitions, transient webcam failure tolerance, the demo feed's determinism and simulation labels,
video capture (fps detection, wall-clock frame skipping, looping, missing files), the background
pipeline (frame records, sensor hand-off, stop, processor failure, loop reset, JPEG encoding), the
serial bridge (JSON parsing, malformed lines, stale readings, alert commands), database
roundtrip/filters/clear, the alarm's cooldown and bounded bookkeeping, PDF report generation, error
paths and a headless Streamlit smoke test of every page.

GitHub Actions runs Ruff and the full suite on Python 3.11 and 3.12 for every push to `main` and
every pull request.

Automated tests do not exercise a physical webcam, a downloaded YOLO model, a real Arduino or audio
output — see [demo/DEMONSTRATION_SCRIPT.md](demo/DEMONSTRATION_SCRIPT.md) for the manual checks.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `streamlit` is not recognised | Activate the virtual environment, or run `python -m streamlit run app.py`. |
| YOLO model fails to load | Check the internet connection; Ultralytics downloads `yolo11n.pt` on first use. The demo scene keeps working without it. |
| Webcam does not open | Close other apps using the camera (Teams, Zoom), try another index, or use a video file. Hosted runtimes cannot use a webcam. Short webcam hiccups no longer stop the pipeline — a permanent failure reports a clear message. |
| Uploaded video shows no frames | Re-encode to H.264 MP4 (`ffmpeg -i in.mov -vcodec libx264 out.mp4`). |
| Analysis is slow on the uploaded clip | Each frame costs ~100 ms of CPU inference. The clip still plays at its own speed; close other CPU-heavy apps, use a shorter clip, or run on a machine with more than two cores. The caption reports the real analysed rate. |
| ETA arrows never appear | Prediction needs a few frames of history and visible ground-point movement; stationary parked objects are intentionally never flagged. |
| Zone picker not shown | `pip install streamlit-image-coordinates` (it is in `requirements.txt`); the rest of the app works without it. |
| `libGL.so.1` error on Linux hosts | Install `libgl1 libglib2.0-0` (already listed in `packages.txt`). |
| No sound | Windows uses the system beep; browsers may block autoplay until you interact with the page. |
| Event history is empty | Start a run; events are written for every risk-state change and zone entry/exit. |
| Where are the logs? | `data/logs/app.log` (rotating, 512 kB × 3). Override the folder with `CROSSING_LOG_DIR`. |
| Sensor node will not connect | Close the Arduino Serial Monitor (it owns the port), use a data USB cable, check `pyserial`, and on Linux add yourself to the `dialout` group. |
| Sensor distance reads `null` | Check HC-SR04 TRIG/ECHO wiring and its 5 V supply; see [hardware/README.md](hardware/README.md). |
| Database path | `data/crossing_monitor.db`, or `/tmp/crossing_monitor` when the project folder is read-only. Override with `CROSSING_DB_PATH`. |

## Deploying to Streamlit Community Cloud (optional)

Main file `app.py`, Python 3.11 (`runtime.txt`), APT packages (`packages.txt`). Webcam input is
disabled there by design; use the demo scene or upload a clip.

## Documentation

- [PROJECT_REPORT.md](PROJECT_REPORT.md) – objective, methodology, results, limitations, future scope.
- [hardware/README.md](hardware/README.md) – parts list, wiring, firmware upload and serial protocol.
- [demo/DEMONSTRATION_SCRIPT.md](demo/DEMONSTRATION_SCRIPT.md) – 3–5 minute demo script.
- `python tools/generate_report.py` – renders the report to `reports/project_report.pdf`.

## Limitations

Single camera only, sensitive to occlusion, night, rain and distance; general-purpose YOLO weights are
not validated for railway environments; tracking is lightweight and not a re-identification system;
motion projection is linear and image-space only; no sensor fusion; no train detection; no
functional-safety certification. See the About page and the report for the full list.
