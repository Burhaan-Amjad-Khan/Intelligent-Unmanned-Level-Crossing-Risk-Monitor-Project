# Project Report — Intelligent Unmanned Level-Crossing Risk Monitor

**Project ID:** ISET_IP - 028 · **Version:** 2.0.0
**Type:** Academic prototype · camera-based risk awareness
**Stack:** Python, Streamlit, OpenCV, Ultralytics YOLO, NumPy, Plotly, ReportLab, SQLite, PySerial, Pytest
**Hardware (optional):** Arduino Uno + HC-SR04 + piezo buzzer + LED + SG90 model barrier (table-top only)
**Quality gates:** Pytest suite (117 tests), Ruff lint, GitHub Actions CI on Python 3.11 & 3.12

> This prototype is not certified railway safety equipment and has no connection to barriers,
> signals, trackside sensors or train movements. It must never be used to operate railway
> infrastructure.

## 1. Abstract

Unmanned level crossings rely on road users noticing an approaching train. This project builds a
single-camera prototype that watches a crossing area, detects the road users that matter there,
decides whether they occupy a configurable danger zone, and communicates a transparent risk level
with the reasoning behind it. It stores events for later review and demonstrates train-approach
scenarios in a clearly labelled simulation. The deliverable is a working Streamlit application with
a tested analysis pipeline, not a claim of operational readiness.

## 2. Objective

1. Acquire video from a webcam, an uploaded clip, or a generated demo scene.
2. Detect people, bicycles, cars, motorcycles, buses and trucks.
3. Let the operator define the crossing danger zone as a polygon.
4. Track road users across frames and measure how long they stay inside the zone.
5. Explain a SAFE / CAUTION / HIGH RISK assessment with explicit contributing factors.
6. Forecast which road users are *moving towards* the zone and show a time-to-entry estimate.
7. Show annotated video, visual alerts and an optional muteable sound alert.
8. Record events with timestamps in SQLite and present history, analytics and exportable reports.
9. Handle unavailable cameras, missing model files and invalid input gracefully.

## 3. Methodology

**Pipeline.** Frame → YOLO detection (supported classes only) → greedy IoU association → ground-point
polygon test → dwell timing → trajectory projection → rule-based risk assessment → annotation →
event logging. Capture and inference run on a background worker thread; the UI only reads an
immutable snapshot, so a slow frame never freezes the page.

**Detection.** Ultralytics `yolo11n` (nano) is used for CPU-friendly inference. Only six road-user
classes plus the reserved `train` label are kept. No detection is ever fabricated: demo detections
come from the synthetic scene's ground truth and are labelled SIMULATED.

**Zone test.** The danger zone is a polygon in normalized coordinates (0–1), so it is independent of
frame resolution. Membership uses the bottom-centre of the bounding box — the point where a road user
touches the road — rather than the box centre, which behaves better for tall objects near the camera.

**Tracking.** Same-class boxes are associated by intersection-over-union with a 0.3 threshold and a
1.5 s maximum age. Tracks carry the zone entry time so dwell time is exact per object, and each
track keeps a ring buffer of its last 12 ground-point samples for motion estimation.

**Trajectory prediction.** For every track outside the zone, a least-squares velocity is fitted to
the recent ground-point history. If the object is effectively stationary or drifting
(< 1.5 % of frame height per second) the prediction is dropped; stale tracks (not seen for over a
second) have their velocity exponentially decayed. The fitted path is then projected in 0.2 s steps
over a 5 s horizon, and the earliest projected crossing of the zone polygon becomes the object's
ETA. Approaching objects get an amber arrow and ETA label on the annotated frame, a dedicated
column in the object table, and contribute 25 points (plus 5 per extra object, up to four) to the
risk score — so a vehicle closing on the crossing is flagged before it enters, which plain
occupancy logic cannot do.

**Risk rules.** Weights are additive and capped at 100:

| Factor | Weight |
| --- | --- |
| Train-approach input active | 35 |
| Road users inside the zone | 45 + 5 per extra user (max +10) |
| Occupancy 4–9 s / 10–19 s / 20 s+ | +5 / +15 / +30 |
| Vulnerable road user involved | +5 |
| Road users moving towards the zone | 25 + 5 per extra (max 4 objects) |
| Approach and occupancy together | +10 |
| Approach while traffic closes on the zone | +5 |

SAFE = 0–24, CAUTION = 25–74, HIGH RISK = 75–100. The score ranks attention; it is not a probability.

**Hardware input (optional).** An Arduino node measures the distance to a model train with an
HC-SR04 sensor, publishes `{"type":"state","distance_cm":…,"approach":…}` JSON lines at 10 Hz and
accepts `{"cmd":"alert","level":…}` commands. `hardware/serial_link.py` parses those lines
tolerantly, discards malformed input, treats readings older than 2 s as unavailable, and reports the
approach flag to the pipeline as source `HARDWARE SENSOR`. The app mirrors the risk state back, so
the buzzer, LED and servo barrier follow the software. It is a proximity switch on a desk, not a
train detector, and it is never connected to real railway equipment.

**Simulation.** `simulation/demo_feed.py` renders a perspective crossing with rails, crossing deck,
crossbuck sign, raised barrier arm, STOP road marking, blinking signal lamps, vehicles, cyclists and
pedestrians using OpenCV primitives, with a muted colour grade and sensor grain so the scene reads as
camera footage rather than clip art. Six scenarios
cover normal traffic, a stalled vehicle, a pedestrian, an approach with a clear crossing, a blocked
crossing with an approach, and recovery to SAFE. The train approach is an input flag, never a
detection.

## 4. Features implemented

- Three-page operations-console dashboard (header status chips, telemetry strip, gauge risk card,
  KPI grid, object table, styled navigation) rather than default Streamlit styling.
- Live video sources: webcam, uploaded clip (paced to the clip's FPS by frame skipping, loops) and
  the generated demo scene, all through one tested pipeline.
- **v2.2 video pipeline:** uploaded clips play at their true frame rate while analysis is capped
  at 12 fps on downscaled frames (dedicated reader and worker threads with a drop-oldest queue),
  so 4K phone footage stays smooth on a laptop; a bundled sample crossing clip runs with one
  click; when PyTorch is blocked (e.g. Windows Smart App Control) the app falls back to OpenCV
  motion analysis, labelled honestly in the interface.
- **Advanced 3D crossing twin:** metre-scale scene with rails and sleepers, boom barriers that
  track the live risk state, a signal head, a camera tower with field-of-view wedge, class-shaped
  vehicle bodies with motion trails and ETA rays, a schematic train pass-through and four camera
  presets.
- **Hardware bench node:** Arduino Nano firmware, wiring guide and serial protocol spec for the
  approach-sensor build (HC-SR04 rangefinder, two IR break-beam sensors, buzzer, status LEDs,
  barrier switch) — the node feeds the approach input and mirrors the risk state on its LEDs and
  buzzer.
- Time-to-zone forecasting with ETA arrows, an approaching KPI tile and object-table column.
- Danger-zone editing three ways: presets, normalized typed points, and an interactive
  click-to-pick editor on a reference frame (with graceful fallback when the picker package is not
  installed).
- Annotated frames with boxes, IDs, class, confidence, dwell time, zone polygon, ETA arrows and a
  status banner; one-click annotated-frame (JPG) download.
- SAFE / CAUTION / HIGH RISK card with score gauge and factor list.
- SQLite events (risk states and ZONE_ENTRY / ZONE_EXIT transitions) with risk, source and
  approach-input filters, free-text search, CSV export, a generated PDF event report (ReportLab) and
  Plotly analytics: risk distribution, score timeline, object classes, events-by-hour, dwell-time
  histogram and the with/without-approach split.
- Rate-limited sound alert (Windows system beep, browser tone elsewhere) and a mute control.
- Rotating file logging (`data/logs/app.log`) for the pipeline, database and hardware layers.
- Respectful error handling for missing model, missing/invalid video, unsupported codecs, invalid
  polygons and unavailable webcams; the pipeline tolerates transient webcam read failures instead
  of dying on the first dropped frame.

## 5. Results

Environment: Python 3.12, Streamlit 1.68, OpenCV 5.1, PyTorch 2.15 (CPU), Ultralytics 8.4,
NumPy 2.1, pandas 2.2, Plotly 6.5, Ruff 0.17.

- **Automated tests:** `pytest -q` → **117 passed** (risk engine 15, trajectory & prediction 11,
  zone 12, tracking 6, pipeline 9, demo feed 7, camera 6, background pipeline 8, hardware 9,
  database 9, alarm 4, PDF report 3, error paths 5, app smoke 3). No failures, no skips.
- **Lint:** `ruff check .` → clean (E/F/W/I/UP/B rules; configured in `pyproject.toml`).
- **Continuous integration:** GitHub Actions workflow runs Ruff + the full Pytest suite on Python
  3.11 and 3.12 for every push to `main` and every pull request.
- **Headless boot check:** `streamlit run app.py --server.headless true` serves HTTP 200 with zero
  errors in the boot log; all three pages also render without exceptions in the Streamlit AppTest
  smoke tests.
- **Real YOLO inference:** `yolo11n` on CPU at 640 px takes about **90 ms per frame (~11 fps)** after
  a 2 s warm-up. On Ultralytics' `bus.jpg` it detected the bus at 0.94 confidence and four persons;
  the same detections flowed through tracking, the zone test and the risk engine (CAUTION 60/100)
  with correct boxes, labels and zone overlay.
- **Real uploaded clip:** a 10 MB pan clip from the same scene was uploaded through the UI and
  processed end-to-end — 3 road users inside the zone, CAUTION 65/100, correct factor list, events
  written to SQLite — while playing at the clip's own pace.
- **Demo pipeline throughput:** 1.5 ms per 800×450 frame (generation, tracking, zone test, risk,
  annotation) on one CPU core in this environment.
- **UI refresh:** the panel reads the newest frame from the background thread every 0.2 s (720 px
  JPEG inlined in the page), while capture and inference run independently in that thread. The
  pipeline sustains ~10 frames/s on this 2-core container when it is the only load and 2–4 frames/s
  while the browser preview also streams.
- **Responsiveness fix:** Start and Stop were rebuilt on every refresh tick, so clicks landed on
  detached elements. Moving the controls outside the refreshing panel and the pipeline off the UI
  thread removed both the frozen page and the unclickable buttons.
- **Prediction behaviour (verified in tests):** a track moving 60 px/s reaches a 320 px-distant zone
  boundary with ETA ≈ 0.73 s ± 0.25; moving away, drifting slowly, already inside, or beyond the
  horizon yields no prediction; a track unseen for 8 s decays below the speed floor and stops
  predicting. A fast mover outside the zone lifts the frame to CAUTION (25/100) with an explicit
  factor and ETA text; a stationary object outside the zone leaves the frame SAFE.
- **Scenario coverage verified:** HIGH RISK is reached by the blocked-crossing scenario (score 95–100)
  and by the escape manoeuvre in the recovery scenario; CAUTION by single occupancy, by approach
  with a clear crossing and by closing traffic on a clear zone; SAFE by empty scenes.
- **Hardware protocol:** verified against a fake serial device in the test suite (parsing, malformed
  lines, stale readings, alert commands, disconnect). Not verified against a physical Arduino here.
- **Not verified here:** real webcam capture, a physical Arduino node, and audio output, because this
  build environment has no camera, no serial device and no audio device. The code paths are present
  with explicit error messages; they need local verification (README, `hardware/README.md`).

## 6. Limitations

- One camera, one view; occlusion, night, rain, dust and distance reduce detection quality.
- General-purpose YOLO weights are not validated for railway operating environments.
- Lightweight IoU tracking without re-identification; IDs can change after long occlusions, and
  constant-velocity projection is a linear approximation of real motion.
- The ETA is measured in image space (pixels/second); without camera calibration it is not a metric
  time-to-collision and the projection window deliberately caps at 5 s.
- Train approach exists only as an explicitly labelled simulated input; no real train data is used.
- The risk score is a documented prioritisation rule, not a calibrated probability.
- The hardware node is a hobby proximity sensor on a table-top model: no speed, direction or
  reliability guarantees, and no fail-safe behaviour.
- No integration with barriers, signals, interlocking or any operational railway system, and no
  functional-safety certification.

## 7. Future scope

Crossing-specific datasets with published precision/recall, multi-camera correlation, reviewed train
detection with a validated interface, barrier-state integration, operator acknowledgement workflow,
long-term trend reporting, and independent functional-safety assessment before any real deployment.

## 8. Conclusion

The prototype demonstrates the complete loop from video input to explained risk state, now extended
with forward-looking motion awareness: the monitor reasons not only about who is inside the danger
zone but also about who is about to enter it, with every factor stated on screen. Clear separation
between real detections and simulated scenarios, a 117-test suite, lint and CI keep the project
verifiable. It is suitable for academic demonstration and as a base for further computer-vision
work, not for operational use.

## References

- Ultralytics YOLO documentation — https://docs.ultralytics.com/
- OpenCV documentation — https://docs.opencv.org/
- Streamlit documentation — https://docs.streamlit.io/
- SQLite documentation — https://sqlite.org/docs.html
