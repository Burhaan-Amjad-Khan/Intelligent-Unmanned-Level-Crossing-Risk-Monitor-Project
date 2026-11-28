"""Streamlit entry point for the Intelligent Unmanned Level-Crossing Risk Monitor."""

from __future__ import annotations

import tempfile
import time
import uuid
from pathlib import Path

import cv2
import pandas as pd
import streamlit as st

from alerts.alarm import Alarm, tone_wav
from config.settings import (
    ALERT_COOLDOWN_SECONDS,
    APP_TAGLINE,
    APP_TITLE,
    CONFIDENCE_DEFAULT,
    CONFIDENCE_RANGE,
    DEFAULT_ZONE,
    EVENT_REPEAT_SECONDS,
    FRAME_DISPLAY_WIDTH,
    FRAME_INTERVAL_SECONDS,
    FRAME_JPEG_QUALITY,
    HISTORY_LIMIT,
    MODEL_NAME,
    PROJECT_ID,
    SAFETY_NOTICE,
    ZONE_PRESETS,
    is_cloud,
)
from dashboard.components import analytics, history_table, objects_table, page_header, risk_panel
from dashboard.styles import inject_css
from database.db_manager import DatabaseManager
from detection.detector import YOLODetector
from detection.object_tracker import IouTracker
from monitoring.camera import VideoSource
from monitoring.danger_zone import parse_zone, zone_preview
from monitoring.video_processor import VideoProcessor
from risk_engine.risk_calculator import RiskCalculator
from simulation.demo_feed import SCENARIOS, DemoFeed

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()


@st.cache_resource(show_spinner=False)
def services():
    return {
        "detector": YOLODetector(),
        "db": DatabaseManager(),
        "alarm": Alarm(),
        "calculator": RiskCalculator(),
    }


service = services()
detector: YOLODetector = service["detector"]
db: DatabaseManager = service["db"]
alarm: Alarm = service["alarm"]
calculator: RiskCalculator = service["calculator"]

try:
    db.initialize()
    db_error = None
except Exception as exc:  # pragma: no cover - depends on the host filesystem
    db_error = f"Event history is unavailable: {exc}"

state = st.session_state
state.setdefault("running", False)
state.setdefault("monitor", None)
state.setdefault("processor", None)
state.setdefault("objects", [])
state.setdefault("assessment", calculator.assess([]))
state.setdefault("last_log", None)
state.setdefault("source_key", None)
state.setdefault("tone", None)
state.setdefault("notice", None)
state.setdefault("last_frame", None)

cloud = is_cloud()
mode_options = ["Demo scene (simulated)"] + ([] if cloud else ["Webcam"]) + ["Video file"]


def encode_frame(frame) -> bytes | None:
    """Downscale and JPEG-encode the annotated frame for the browser."""
    height, width = frame.shape[:2]
    if width > FRAME_DISPLAY_WIDTH:
        scale = FRAME_DISPLAY_WIDTH / width
        frame = cv2.resize(frame, (FRAME_DISPLAY_WIDTH, int(height * scale)),
                           interpolation=cv2.INTER_AREA)
    ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, FRAME_JPEG_QUALITY])
    return buffer.tobytes() if ok else None

# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="eyebrow">' + PROJECT_ID + "</div>"
        '<div class="brand-title">Level-Crossing Risk Monitor</div>'
        '<div class="brand-sub">Camera-based visual awareness · demonstration prototype</div></div>',
        unsafe_allow_html=True,
    )
    page = st.radio("Navigation", ["Monitor", "History & analytics", "About"],
                    key="page", label_visibility="collapsed")

    st.markdown('<div class="side-label">Video source</div>', unsafe_allow_html=True)
    mode = st.radio("Video source", mode_options, label_visibility="collapsed")
    scenario_name, upload, cam_index = list(SCENARIOS)[0], None, 0
    if mode.startswith("Demo"):
        scenario_name = st.selectbox("Demonstration scenario", list(SCENARIOS))
        st.caption(SCENARIOS[scenario_name].brief)
    elif mode == "Video file":
        upload = st.file_uploader("Upload a video", type=["mp4", "avi", "mov", "mkv", "webm"])
        st.caption("Clips loop automatically. First frame appears once playback starts.")
    else:
        cam_index = st.number_input("Camera index", min_value=0, max_value=10, value=0, step=1)

    if cloud:
        st.caption("Hosted runtime: the host webcam is not available. Use the demo scene or a video file.")
    if not mode.startswith("Demo"):
        if detector.ready:
            st.caption(f"YOLO {MODEL_NAME}: loaded.")
        elif st.button("Load YOLO model", width="stretch",
                       help="First load downloads the weights and needs internet access."):
            with st.spinner("Loading YOLO weights…"):
                detector.load()
            st.rerun()
        if detector.error:
            st.caption(detector.error)

    st.markdown('<div class="side-label">Danger zone</div>', unsafe_allow_html=True)
    preset_name = st.selectbox("Zone preset", list(ZONE_PRESETS))
    preset_text = "; ".join(f"{x:.2f},{y:.2f}" for x, y in ZONE_PRESETS[preset_name])
    zone_text = st.text_area(
        "Polygon points (x,y; …)",
        value=preset_text,
        height=84,
        key=f"zone_{preset_name.replace(' ', '_')}",
        help="Normalized frame coordinates from 0 to 1. Three or more points.",
    )
    try:
        zone = parse_zone(zone_text)
        zone_error = None
    except ValueError as exc:
        zone, zone_error = list(DEFAULT_ZONE), str(exc)
    st.image(zone_preview(zone), channels="BGR", width=260, caption="Danger zone preview")
    if zone_error:
        st.error(zone_error)

    st.markdown('<div class="side-label">Detection</div>', unsafe_allow_html=True)
    confidence = st.slider("Confidence threshold", *CONFIDENCE_RANGE, CONFIDENCE_DEFAULT, 0.05)
    sound_on = st.toggle("Sound alert on HIGH RISK", value=True,
                         help="Rate-limited warning tone. Mute at any time.")
    alarm.muted = not sound_on

    st.divider()
    st.caption("Educational prototype. No connection to railway signalling, gates or trains.")


# --------------------------------------------------------------------------- pages
def render_monitor(*, zone, zone_error, confidence, sound_on, mode, scenario_name,
                   upload, cam_index, source_signature):
    source_short = ("Demo scene" if mode.startswith("Demo")
                    else "Webcam" if mode == "Webcam" else "Video file")
    demo = mode.startswith("Demo")
    model_pill = ("No model required", "") if demo else (
        f"YOLO {detector.status}", "ok" if detector.ready else "warn")
    page_header(
        "Live monitor",
        "Annotated frames, danger-zone occupancy and an explained risk level for the current frame.",
        [
            (f"<b>{source_short}</b>", ""),
            model_pill,
            ("Zone valid", "ok") if not zone_error else ("Zone invalid", "bad"),
            ("Hosted runtime" if cloud else "Local runtime", "warn" if cloud else ""),
        ],
    )

    def stop_monitor():
        monitor = st.session_state.get("monitor")
        if isinstance(monitor, VideoSource):
            monitor.release()
        st.session_state.monitor = None
        st.session_state.processor = None
        st.session_state.running = False
        st.session_state.last_log = None

    def start_monitor():
        st.session_state.notice = None
        stop_monitor()
        if mode.startswith("Demo"):
            st.session_state.monitor = DemoFeed(scenario_name)
        elif mode == "Video file":
            if upload is None:
                st.session_state.notice = "Choose a video file in the sidebar before starting."
            else:
                suffix = Path(upload.name).suffix or ".mp4"
                target = Path(tempfile.gettempdir()) / f"crossing_{uuid.uuid4().hex[:10]}{suffix}"
                target.write_bytes(upload.getvalue())
                source = VideoSource()
                if source.open(str(target)):
                    st.session_state.monitor = source
                else:
                    st.session_state.notice = source.description
        else:
            source = VideoSource()
            if source.open(int(cam_index)):
                st.session_state.monitor = source
            else:
                st.session_state.notice = source.description

        if st.session_state.monitor is None:
            return
        st.session_state.processor = VideoProcessor(
            detector=detector, tracker=IouTracker(), calculator=calculator)
        st.session_state.source_key = source_signature
        st.session_state.running = True
        st.session_state.last_log = None
        st.session_state.last_frame = None
        st.session_state.assessment = calculator.assess([])
        if not mode.startswith("Demo"):
            with st.spinner("Loading YOLO weights (the first run downloads the model)…"):
                if not detector.load():
                    st.session_state.notice = detector.error

    def next_result():
        monitor = st.session_state.monitor
        processor = st.session_state.processor
        if monitor is None or processor is None:
            return None
        if isinstance(monitor, DemoFeed):
            packet = monitor.step()
            return processor.process(
                packet.frame, zone, detections=packet.detections,
                approach=packet.approach, approach_source="SIMULATED FEED",
                source_label="DEMO SCENE (SIMULATED)", now=time.monotonic(),
            )
        ok, frame = monitor.read()
        if not ok:
            st.session_state.notice = monitor.description
            stop_monitor()
            return None
        return processor.process(
            frame, zone, confidence=confidence, approach=False,
            approach_source="NO TRAIN FEED", source_label="LIVE YOLO (REAL CAMERA)",
            now=time.monotonic(),
        )

    def log_result(result):
        st.session_state.assessment = result.assessment
        st.session_state.objects = result.objects
        if db_error:
            return
        label = "Demo scene (simulated)" if mode.startswith("Demo") else "Live camera"
        try:
            for transition in result.transitions:
                db.add_event(
                    result.assessment, event_type=transition["kind"], source=label,
                    objects=result.objects, approach=result.approach,
                    detail=f"{str(transition['label']).title()} #{transition['track_id']}",
                )
            signature = (
                result.assessment.state,
                tuple(sorted(obj["label"] for obj in result.objects if obj["in_zone"])),
            )
            previous = st.session_state.last_log
            now = time.monotonic()
            changed = previous is None or previous[0][0] != signature[0]
            repeat = (result.assessment.state != "SAFE" and previous is not None
                      and now - previous[1] >= EVENT_REPEAT_SECONDS)
            if changed or repeat:
                db.add_event(result.assessment, event_type="RISK", source=label,
                             objects=result.objects, approach=result.approach)
                st.session_state.last_log = (signature, now)
        except Exception as exc:
            st.session_state.notice = f"Could not save the event: {exc}"

    def caption_text():
        if mode.startswith("Demo"):
            feed = st.session_state.monitor
            elapsed = feed.elapsed() % SCENARIOS[scenario_name].duration if isinstance(feed, DemoFeed) else 0.0
            return (f"Demo scene · {scenario_name} · {elapsed:04.1f}s / "
                    f"{SCENARIOS[scenario_name].duration:.0f}s loop · synthetic frames and "
                    "simulated train-approach input")
        monitor = st.session_state.monitor
        return (f"{getattr(monitor, 'description', 'Live source')} · confidence {confidence:.2f} · "
                "detections are genuine YOLO output")

    def empty_stage():
        if mode.startswith("Demo"):
            return ('<div class="empty-stage"><strong>Ready to demonstrate</strong>'
                    f"Press <b>Start</b> to play “{scenario_name}”. Frames are generated with OpenCV, "
                    "and every detection plus the train approach is labelled simulated.</div>")
        if mode == "Video file":
            return ('<div class="empty-stage"><strong>No video playing</strong>'
                    "Upload a clip in the sidebar and press <b>Start</b>. The clip loops and is "
                    "processed with genuine YOLO detections.</div>")
        return ('<div class="empty-stage"><strong>No camera feed</strong>'
                "Press <b>Start</b> to open the selected webcam. Hosted runtimes must use a video "
                "file or the demo scene.</div>")

    def provenance_text():
        if mode.startswith("Demo"):
            return ('<div class="provenance"><b>Provenance</b><br>Frames: generated demo scene '
                    "(simulated)<br>Detections: simulated ground truth<br>Train approach: simulated</div>")
        return ('<div class="provenance"><b>Provenance</b><br>Frames: real camera or video file<br>'
                "Detections: genuine YOLO output<br>Train approach: no feed, never invented</div>")

    @st.fragment(run_every=FRAME_INTERVAL_SECONDS, key="monitor-panel")
    def monitor_panel():
        current = st.session_state
        if current.running and current.source_key != source_signature:
            start_monitor()

        controls = st.columns([1, 1, 3.4])
        if controls[0].button("Start" if not current.running else "Restart",
                              type="primary", width="stretch"):
            start_monitor()
        if controls[1].button("Stop", width="stretch", disabled=not current.running):
            stop_monitor()

        if st.session_state.notice:
            st.warning(st.session_state.notice)
        if zone_error:
            st.info(f"Using the default zone: {zone_error}")
        if db_error:
            st.error(db_error)

        result = next_result() if st.session_state.running else None
        if result is not None and result.frame is not None:
            log_result(result)
            st.session_state.last_frame = encode_frame(result.frame)

        video_col, side_col = st.columns([1.6, 1], gap="medium")
        with video_col:
            if st.session_state.last_frame is not None:
                st.image(st.session_state.last_frame, width="stretch")
                st.caption(caption_text() if result is not None else
                           "Stopped · last processed frame and assessment are kept for reference")
            else:
                st.markdown(empty_stage(), unsafe_allow_html=True)
        with side_col:
            risk_panel(st.session_state.assessment)
            metrics = st.columns(2)
            metrics[0].metric("Tracked objects", len(st.session_state.objects))
            metrics[1].metric("Inside zone",
                              sum(1 for obj in st.session_state.objects if obj["in_zone"]))
            st.markdown('<div class="side-label">Objects in view</div>', unsafe_allow_html=True)
            objects_table(st.session_state.objects)
            st.markdown(provenance_text(), unsafe_allow_html=True)

        if (st.session_state.running and sound_on
                and st.session_state.assessment.state == "HIGH RISK"):
            key = "high:" + ",".join(sorted(
                obj["label"] for obj in st.session_state.objects if obj["in_zone"]))
            if alarm.trigger(key, ALERT_COOLDOWN_SECONDS) == "web":
                st.session_state.tone = {"wav": tone_wav(), "shown": False}
        tone = st.session_state.tone
        if tone and not tone["shown"]:
            st.audio(tone["wav"], format="audio/wav", autoplay=True)
            tone["shown"] = True

    monitor_panel()


def render_history():
    rows, summary = [], {"total": 0, "by_risk": {}, "zone_entries": 0, "last": None}
    if not db_error:
        try:
            rows = db.history(limit=HISTORY_LIMIT)
            summary = db.summary()
        except Exception as exc:
            st.error(f"Event history could not be read: {exc}")

    page_header(
        "History & analytics",
        "Every risk state change and danger-zone crossing, stored in the local SQLite database.",
        [
            (f"<b>{summary['total']}</b> events", ""),
            (f"<b>{summary['zone_entries']}</b> zone entries", ""),
            (f"Last: {(summary['last'] or '—').replace('T', ' ')}", ""),
        ],
    )

    top = st.columns(4)
    top[0].metric("Events recorded", summary["total"])
    top[1].metric("HIGH RISK events", summary["by_risk"].get("HIGH RISK", 0))
    top[2].metric("CAUTION events", summary["by_risk"].get("CAUTION", 0))
    top[3].metric("Zone entries", summary["zone_entries"])

    st.markdown('<div class="side-label">Filters</div>', unsafe_allow_html=True)
    filters = st.columns([1, 1, 2])
    risk_filter = filters[0].selectbox("Risk level", ["All", "SAFE", "CAUTION", "HIGH RISK"])
    source_filter = filters[1].selectbox("Source", ["All"] + sorted({row["source"] for row in rows}))
    search = filters[2].text_input("Search objects or explanation",
                                  placeholder="car, pedestrian, dwell…")

    filtered = [
        row for row in rows
        if (risk_filter == "All" or row["risk_level"] == risk_filter)
        and (source_filter == "All" or row["source"] == source_filter)
        and (not search or search.lower() in f"{row['objects']} {row['reason']}".lower())
    ]
    st.caption(f"{len(filtered)} of {len(rows)} stored events shown")
    history_table(filtered)
    if filtered:
        st.download_button(
            "Download CSV",
            pd.DataFrame(filtered).to_csv(index=False).encode("utf-8"),
            file_name="crossing_events.csv",
            mime="text/csv",
        )

    st.divider()
    st.subheader("Analytics")
    analytics(filtered)


def render_about():
    page_header(
        "About the project",
        f"{APP_TITLE} · {PROJECT_ID}",
        [("Academic prototype", ""), (MODEL_NAME, ""), ("Streamlit · OpenCV · SQLite", "")],
    )
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown(
            """
#### Objective
Demonstrate automated visual situational awareness at an unmanned level crossing: detect road
users near the track, decide whether they occupy a configurable danger zone, and communicate a
risk level with the reasoning behind it.

#### How a frame is processed
1. A frame arrives from a webcam, an uploaded clip, or the generated demo scene.
2. YOLO returns detections restricted to person, bicycle, car, motorcycle, bus and truck.
3. An IoU tracker keeps a stable ID per road user across frames.
4. The bottom-centre of each box (the ground contact point) is tested against the zone polygon.
5. Entry and exit are timestamped, and dwell time inside the zone is measured.
6. The rule engine produces SAFE, CAUTION or HIGH RISK with a score and explicit factors.
7. The annotated frame is displayed, non-SAFE states are written to SQLite, and an optional
   rate-limited tone plays for HIGH RISK.
"""
        )
        st.markdown(
            """
#### Risk rules
| Situation | Level | Score |
| --- | --- | --- |
| Zone clear, no approach input | SAFE | 0 |
| Approach input active, zone clear | CAUTION | 35 |
| 1–3 road users inside the zone | CAUTION | 45–55 |
| Sustained occupancy (4 s / 10 s / 20 s) | escalation | +5 / +15 / +30 |
| Vulnerable road user (person, bicycle, motorcycle) | escalation | +5 |
| Approach plus occupancy, or 20 s+ blockage | HIGH RISK | 75–100 |

Scores prioritise attention. They are **not** accident probabilities.
"""
        )
        st.markdown(
            """
#### Limitations
- Single camera, single view; occlusion, night, rain and dust degrade detection.
- YOLO is a general model and is not validated for railway operating environments.
- Tracking is a lightweight IoU association, not a re-identification or multi-camera system.
- Train approach exists only as a simulated demo input or an explicit absence of data;
  nothing is inferred about a real train.
- No connection to barriers, signals, trackside sensors or train control, and no certification.
"""
        )
    with right:
        st.markdown(
            """
#### Technology
**Python 3.11+**, Streamlit, OpenCV, Ultralytics YOLO (`yolo11n`), NumPy, Plotly, SQLite, Pytest.
The model is loaded once and shared; if weights cannot be downloaded, the demo scene still runs.
"""
        )
        st.markdown(
            """
#### Data and privacy
Frames are processed in memory only and are never uploaded. The SQLite file stores event
metadata (time, risk, class, dwell, explanation) — no images and no personal identifiers.
"""
        )
        st.warning(SAFETY_NOTICE)
        st.markdown(
            """
#### Future scope
Validated crossing-specific datasets and metrics, multi-camera correlation, a reviewed train
detection interface, barrier state integration, operator alerts, long-term trend reporting, and
independent functional-safety assessment before any real deployment.
"""
        )
    st.caption(APP_TAGLINE)


if page == "Monitor":
    source_signature = (
        mode, scenario_name, int(cam_index),
        getattr(upload, "name", None), getattr(upload, "size", None),
    )
    render_monitor(
        zone=zone, zone_error=zone_error, confidence=confidence, sound_on=sound_on,
        mode=mode, scenario_name=scenario_name, upload=upload, cam_index=cam_index,
        source_signature=source_signature,
    )
elif page == "History & analytics":
    render_history()
else:
    render_about()
