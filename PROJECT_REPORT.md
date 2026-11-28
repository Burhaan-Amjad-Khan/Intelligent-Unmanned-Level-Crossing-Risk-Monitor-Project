# Project Report — Intelligent Unmanned Level-Crossing Risk Monitor

**Project ID:** ISET_IP - 028
**Type:** Academic prototype · camera-based risk awareness
**Stack:** Python, Streamlit, OpenCV, Ultralytics YOLO, NumPy, Plotly, SQLite, Pytest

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
6. Show annotated video, visual alerts and an optional muteable sound alert.
7. Record events with timestamps in SQLite and present history and analytics.
8. Handle unavailable cameras, missing model files and invalid input gracefully.

## 3. Methodology

**Pipeline.** Frame → YOLO detection (supported classes only) → greedy IoU association → ground-point
polygon test → dwell timing → rule-based risk assessment → annotation → event logging.

**Detection.** Ultralytics `yolo11n` (nano) is used for CPU-friendly inference. Only six road-user
classes plus the reserved `train` label are kept. No detection is ever fabricated: demo detections
come from the synthetic scene's ground truth and are labelled SIMULATED.

**Zone test.** The danger zone is a polygon in normalized coordinates (0–1), so it is independent of
frame resolution. Membership uses the bottom-centre of the bounding box — the point where a road user
touches the road — rather than the box centre, which behaves better for tall objects near the camera.

**Tracking.** Same-class boxes are associated by intersection-over-union with a 0.3 threshold and a
1.5 s maximum age. Tracks carry the zone entry time so dwell time is exact per object.

**Risk rules.** Weights are additive and capped at 100:

| Factor | Weight |
| --- | --- |
| Train-approach input active | 35 |
| Road users inside the zone | 45 + 5 per extra user (max +10) |
| Occupancy 4–9 s / 10–19 s / 20 s+ | +5 / +15 / +30 |
| Vulnerable road user involved | +5 |
| Approach and occupancy together | +10 |

SAFE = 0–24, CAUTION = 25–74, HIGH RISK = 75–100. The score ranks attention; it is not a probability.

**Simulation.** `simulation/demo_feed.py` renders a perspective crossing with rails, crossing deck,
blinking signal lamps, vehicles, cyclists and pedestrians using OpenCV primitives. Six scenarios
cover normal traffic, a stalled vehicle, a pedestrian, an approach with a clear crossing, a blocked
crossing with an approach, and recovery to SAFE. The train approach is an input flag, never a
detection.

## 4. Features implemented

- Three-page dashboard: Monitor, History & analytics, About.
- Editable danger zone with presets, normalized input, validation and live preview.
- Annotated frames with boxes, IDs, class, confidence, dwell time, zone polygon and status banner.
- SAFE / CAUTION / HIGH RISK card with score bar and factor list.
- SQLite events (risk states and ZONE_ENTRY / ZONE_EXIT transitions) with filters, CSV export and
  Plotly charts (risk distribution, score timeline, object classes).
- Rate-limited sound alert (Windows system beep, browser tone elsewhere) and a mute control.
- Respectful error handling for missing model, missing/invalid video, unsupported codecs, invalid
  polygons and unavailable webcams.

## 5. Results

Environment: Python 3.12.3, Streamlit 1.67, OpenCV 4.14, NumPy 2.5, pandas 3.1, Plotly 6.9.

- **Automated tests:** `pytest -q` → **58 passed** (risk engine 9, zone 12, tracking 6, pipeline 7,
  demo feed 7, database 9, error paths 5, app smoke 3). No failures, no skips.
- **Demo pipeline throughput:** 1.5 ms per 800×450 frame (generation, tracking, zone test, risk,
  annotation) on one CPU core in this environment.
- **UI refresh:** 2.5 frames/s (0.4 s interval, 720 px JPEG frames) through Streamlit, which keeps
  the displayed frame and the risk card in step; higher refresh rates made the browser lag behind the
  analysis and starve the image download.
- **Scenario coverage verified:** HIGH RISK is reached by the blocked-crossing scenario (score 95–100)
  and by the escape manoeuvre in the recovery scenario; CAUTION by single occupancy and by approach
  with a clear crossing; SAFE by empty scenes.
- **Not verified here:** real webcam capture, YOLO weight download/inference and audio output, because
  this build environment has no camera, no torch/ultralytics installation and no audio device. The
  code paths are present with explicit error messages; they need local verification (README).

## 6. Limitations

- One camera, one view; occlusion, night, rain, dust and distance reduce detection quality.
- General-purpose YOLO weights are not validated for railway operating environments.
- Lightweight IoU tracking without re-identification; IDs can change after long occlusions.
- Train approach exists only as an explicitly labelled simulated input; no real train data is used.
- The risk score is a documented prioritisation rule, not a calibrated probability.
- No integration with barriers, signals, interlocking or any operational railway system, and no
  functional-safety certification.

## 7. Future scope

Crossing-specific datasets with published precision/recall, multi-camera correlation, reviewed train
detection with a validated interface, barrier-state integration, operator acknowledgement workflow,
long-term trend reporting, and independent functional-safety assessment before any real deployment.

## 8. Conclusion

The prototype demonstrates the complete loop from video input to explained risk state, with clear
separation between real detections and simulated scenarios. It is suitable for academic
demonstration and as a base for further computer-vision work, not for operational use.

## References

- Ultralytics YOLO documentation — https://docs.ultralytics.com/
- OpenCV documentation — https://docs.opencv.org/
- Streamlit documentation — https://docs.streamlit.io/
- SQLite documentation — https://sqlite.org/docs.html
