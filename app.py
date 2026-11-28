"""Streamlit entry point for the Intelligent Unmanned Level-Crossing Risk Monitor."""

from __future__ import annotations

import os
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
from dashboard.components import (
    analytics,
    empty_stage,
    history_table,
    kpi_grid,
    objects_list,
    page_intro,
    provenance,
    risk_panel,
    telemetry,
    topbar,
)
from dashboard.styles import inject_css
from database.db_manager import DatabaseManager
from detection.detector import YOLODetector
from detection.object_tracker import IouTracker
from hardware.serial_link import HardwareLink, available_ports
from monitoring.camera import VideoSource
from monitoring.danger_zone import parse_zone, zone_preview
from monitoring.video_processor import VideoProcessor
from risk_engine.risk_calculator import RiskCalculator
from simulation.demo_feed import SCENARIOS, DemoFeed

st.set_page_config(page_title=APP_TITLE, page_icon="🚦", layout="wide",
                   initial_sidebar_state="expanded")
inject_css()


@st.cache_resource(show_spinner=False)
def services():
    return {
        "detector": YOLODetector(),
        "db": DatabaseManager(),
        "alarm": Alarm(),
        "calculator": RiskCalculator(),
        "link": HardwareLink(),
    }


service = services()
detector: YOLODetector = service["detector"]
db: DatabaseManager = service["db"]
alarm: Alarm = service["alarm"]
calculator: RiskCalculator = service["calculator"]
link: HardwareLink = service["link"]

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
state.setdefault("last_hw_alert", None)
state.setdefault("sensor", None)
state.setdefault("fps", 0.0)
state.setdefault("last_tick", None)
state.setdefault("session_events", 0)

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
        '<div class="side-brand"><div class="mark">LC</div><div>'
        '<div class="name">Level-Crossing Monitor</div>'
        f'<div class="meta">{PROJECT_ID}</div></div></div>',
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
        st.caption("MP4 / AVI / MOV / MKV / WEBM. Playback loops and runs real YOLO detection.")
    else:
        cam_index = st.number_input("Camera index", min_value=0, max_value=10, value=0, step=1)

    if cloud:
        st.caption("Hosted runtime: no host webcam. Use a video file or the demo scene.")
    if not mode.startswith("Demo"):
        if detector.ready:
            st.caption(f"YOLO {MODEL_NAME} loaded · {detector.status}")
        elif st.button("Load YOLO model", width="stretch",
                       help="Downloads the nano weights on first use."):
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
        height=80,
        key=f"zone_{preset_name.replace(' ', '_')}",
        help="Normalized frame coordinates from 0 to 1, three or more points.",
    )
    try:
        zone = parse_zone(zone_text)
        zone_error = None
    except ValueError as exc:
        zone, zone_error = list(DEFAULT_ZONE), str(exc)
    st.image(zone_preview(zone), channels="BGR", width=252, caption="Danger zone preview")
    if zone_error:
        st.error(zone_error)

    st.markdown('<div class="side-label">Detection and alerting</div>', unsafe_allow_html=True)
    confidence = st.slider("Confidence threshold", *CONFIDENCE_RANGE, CONFIDENCE_DEFAULT, 0.05)
    sound_on = st.toggle("Sound alert on HIGH RISK", value=True,
                         help="Rate-limited warning tone. Mute at any time.")
    alarm.muted = not sound_on

    with st.expander("Approach sensor · hardware", expanded=link.connected):
        st.caption(
            "Bench HC-SR04 node on a table-top model. It is not real railway equipment and "
            "never controls real barriers or signals."
        )
        use_hardware = st.checkbox("Use sensor for approach input", key="use_hardware")
        port_default = "COM3" if os.name == "nt" else "/dev/ttyUSB0"
        ports = available_ports()
        if ports:
            choice = st.selectbox("Serial port", ports + ["Manual entry…"])
            port = st.text_input("Port", value=port_default) if choice == "Manual entry…" else choice
        else:
            st.caption("No serial ports detected. Plug the node in, then reload this page.")
            port = st.text_input("Port", value=port_default, key="hw_port")

        if link.connected:
            reading = link.poll()
            distance = "—" if reading.distance_cm is None else f"{reading.distance_cm:.0f} cm"
            st.markdown(
                f'<span class="chip ok"><i></i>connected · {link.port}</span> '
                f'<span class="chip">{distance}</span> '
                f'<span class="chip {"bad" if reading.approach else ""}">'
                f'{"approach" if reading.approach else "clear"}</span>',
                unsafe_allow_html=True,
            )
            if reading.error:
                st.warning(reading.error)
            if st.button("Disconnect sensor", width="stretch"):
                link.close()
                st.session_state.last_hw_alert = None
                st.rerun()
        else:
            if st.button("Connect sensor node", type="primary", width="stretch"):
                if link.connect(port):
                    st.rerun()
                else:
                    st.session_state.hw_message = link.error
            if st.session_state.get("hw_message"):
                st.error(st.session_state.hw_message)
            if not use_hardware:
                st.caption("Optional. Live camera analysis works without a sensor.")

    st.divider()
    st.caption("Educational prototype · not connected to railway signalling, gates or trains.")


# --------------------------------------------------------------------------- pages
def render_monitor(*, zone, zone_error, confidence, sound_on, mode, scenario_name,
                   upload, cam_index, source_signature):
    demo = mode.startswith("Demo")
    source_short = "Demo scene" if demo else ("Webcam" if mode == "Webcam" else "Video file")
    page_intro(
        "Live monitor",
        "Annotated frames, danger-zone occupancy and an explained risk level for the current frame.",
    )
    telemetry([
        ("Source", source_short, "" if demo else "info"),
        ("Model", "simulated feed" if demo else f"yolo11n · {detector.status}",
         "warn" if demo else ("ok" if detector.ready else "warn")),
        ("Approach sensor", "connected" if link.connected else "not connected",
         "ok" if link.connected else ""),
        ("Danger zone", f"{len(zone)} points", "ok" if not zone_error else "bad"),
    ])

    def stop_monitor():
        monitor = st.session_state.get("monitor")
        if isinstance(monitor, VideoSource):
            monitor.release()
        st.session_state.monitor = None
        st.session_state.processor = None
        st.session_state.running = False
        st.session_state.last_log = None
        if link.connected:
            link.alert("SAFE")
            st.session_state.last_hw_alert = "SAFE"

    def start_monitor():
        st.session_state.notice = None
        st.session_state.hw_message = None
        stop_monitor()
        if demo:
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
        st.session_state.session_events = 0
        if not demo:
            with st.spinner("Loading YOLO weights (the first run downloads the model)…"):
                if not detector.load():
                    st.session_state.notice = detector.error

    def sensor_input():
        """Return (approach, source_label) from the bench sensor, if it is in use."""
        if not st.session_state.get("use_hardware") or not link.connected:
            return False, "NO TRAIN FEED"
        reading = link.poll()
        st.session_state.sensor = reading
        if reading.error:
            return False, "NO TRAIN FEED"
        return bool(reading.approach), "HARDWARE SENSOR"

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
        approach, approach_source = sensor_input()
        return processor.process(
            frame, zone, confidence=confidence, approach=approach,
            approach_source=approach_source, source_label="LIVE YOLO (REAL CAMERA)",
            now=time.monotonic(),
        )

    def log_result(result):
        st.session_state.assessment = result.assessment
        st.session_state.objects = result.objects
        if db_error:
            return
        label = "Demo scene (simulated)" if demo else "Live camera"
        if result.approach and link.connected:
            label = "Live camera + sensor"
        try:
            for transition in result.transitions:
                db.add_event(
                    result.assessment, event_type=transition["kind"], source=label,
                    objects=result.objects, approach=result.approach,
                    detail=f"{str(transition['label']).title()} #{transition['track_id']}",
                )
                st.session_state.session_events += 1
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
                st.session_state.session_events += 1
        except Exception as exc:
            st.session_state.notice = f"Could not save the event: {exc}"

    def caption_text():
        fps = st.session_state.fps
        if demo:
            feed = st.session_state.monitor
            duration = SCENARIOS[scenario_name].duration
            elapsed = feed.elapsed() % duration if isinstance(feed, DemoFeed) else 0.0
            return (f"Demo scene · {scenario_name} · {elapsed:04.1f}s / {duration:.0f}s loop · "
                    f"{fps:.1f} fps · synthetic frames, simulated approach")
        monitor = st.session_state.monitor
        sensor = st.session_state.sensor
        extra = ""
        if sensor is not None and sensor.distance_cm is not None:
            extra = f" · sensor {sensor.distance_cm:.0f} cm"
        return (f"{getattr(monitor, 'description', 'Live source')} · confidence {confidence:.2f} · "
                f"{fps:.1f} fps{extra}")

    def empty_message():
        if demo:
            return ("Ready to demonstrate",
                    f"Press Start to play “{scenario_name}”. Frames are generated with OpenCV; "
                    "detections and the train approach are labelled simulated.")
        if mode == "Video file":
            return ("No video playing",
                    "Upload a clip in the sidebar and press Start. The clip loops and is processed "
                    "with genuine YOLO detections.")
        return ("No camera feed",
                "Press Start to open the selected webcam. Hosted runtimes must use a video file "
                "or the demo scene.")

    def provenance_lines():
        if demo:
            return ["Frames: generated demo scene (simulated)",
                    "Detections: simulated ground truth",
                    "Approach: simulated feed"]
        sensor = st.session_state.sensor
        sensor_text = "hardware sensor" if (st.session_state.get("use_hardware")
                                            and link.connected) else "no feed"
        distance = (f" ({sensor.distance_cm:.0f} cm)" if sensor and sensor.distance_cm is not None
                    and st.session_state.get("use_hardware") else "")
        return ["Frames: real camera or video file",
                "Detections: genuine YOLO output",
                f"Approach: {sensor_text}{distance}"]

    @st.fragment(run_every=FRAME_INTERVAL_SECONDS, key="monitor-panel")
    def monitor_panel():
        current = st.session_state
        if current.running and current.source_key != source_signature:
            start_monitor()

        controls = st.columns([0.85, 0.85, 3.2], vertical_alignment="center")
        if controls[0].button("Start" if not current.running else "Restart",
                              type="primary", width="stretch"):
            start_monitor()
            st.rerun()
        if controls[1].button("Stop", width="stretch", disabled=not current.running):
            stop_monitor()
        with controls[2]:
            if current.running:
                st.markdown(
                    '<div class="live-line"><span class="live-dot"></span>'
                    f"streaming · {current.fps:.1f} fps · {source_short.lower()}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="live-line"><span class="live-dot idle"></span>idle · press start</div>',
                    unsafe_allow_html=True,
                )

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
            now = time.monotonic()
            previous = st.session_state.last_tick
            if previous:
                instantaneous = 1.0 / max(1e-3, now - previous)
                st.session_state.fps = 0.75 * st.session_state.fps + 0.25 * instantaneous
            st.session_state.last_tick = now
            if link.connected and st.session_state.get("last_hw_alert") != result.assessment.state:
                link.alert(result.assessment.state)
                st.session_state.last_hw_alert = result.assessment.state

        video_col, side_col = st.columns([1.7, 1], gap="medium")
        with video_col:
            if st.session_state.last_frame is not None:
                st.image(st.session_state.last_frame, width="stretch")
                st.markdown(
                    f'<div class="stage-note">{caption_text() if result is not None else "Stopped · last processed frame retained"}</div>',
                    unsafe_allow_html=True,
                )
            else:
                title, message = empty_message()
                empty_stage(title, message)
        with side_col:
            risk_panel(st.session_state.assessment)
            objects = st.session_state.objects
            in_zone = [obj for obj in objects if obj["in_zone"]]
            longest = max((obj["dwell"] for obj in in_zone), default=0.0)
            kpi_grid([
                ("Tracked", len(objects), "road users in frame"),
                ("In zone", len(in_zone), "inside the danger zone"),
                ("Longest dwell", f"{longest:.1f}s", "continuous occupancy"),
                ("Session events", st.session_state.session_events, "saved to SQLite"),
            ])
            st.markdown('<div class="section-label">Objects in view</div>', unsafe_allow_html=True)
            objects_list(objects)
            provenance(provenance_lines())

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

    page_intro(
        "History & analytics",
        "Every risk state change and danger-zone crossing, stored in the local SQLite database.",
    )
    kpi_grid([
        ("Events recorded", summary["total"], "risk states and transitions"),
        ("HIGH RISK", summary["by_risk"].get("HIGH RISK", 0), "highest priority states"),
        ("CAUTION", summary["by_risk"].get("CAUTION", 0), "attention states"),
        ("Zone entries", summary["zone_entries"], "road users entering the zone"),
    ], columns=4)

    st.markdown('<div class="section-label">Filters</div>', unsafe_allow_html=True)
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
    shown = (summary["last"] or "—").replace("T", " ")
    st.caption(f"{len(filtered)} of {len(rows)} stored events shown · last event {shown}")
    history_table(filtered)
    if filtered:
        st.download_button(
            "Download CSV",
            pd.DataFrame(filtered).to_csv(index=False).encode("utf-8"),
            file_name="crossing_events.csv",
            mime="text/csv",
        )

    st.markdown('<div class="section-label">Analytics</div>', unsafe_allow_html=True)
    analytics(filtered)


def render_about():
    page_intro("About the project", f"{APP_TITLE} · {PROJECT_ID}")
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown(
            """
#### Objective
Demonstrate automated visual situational awareness at an unmanned level crossing: detect road
users near the track, decide whether they occupy a configurable danger zone, and report a risk
level with the reasoning behind it.

#### How a frame is processed
1. A frame arrives from a webcam, an uploaded clip, or the generated demo scene.
2. YOLO detects person, bicycle, car, motorcycle, bus and truck (nano model, CPU friendly).
3. An IoU tracker keeps a stable ID per road user across frames.
4. The ground contact point of each box is tested against the zone polygon.
5. Entry and exit are timestamped and dwell time inside the zone is measured.
6. The rule engine returns SAFE / CAUTION / HIGH RISK with a score and explicit factors.
7. The annotated frame is displayed, events go to SQLite, and an optional tone sounds.

#### Risk weights
| Factor | Weight |
| --- | --- |
| Approach input active | 35 |
| Road users inside the zone | 45 + 5 per extra user |
| Occupancy 4 / 10 / 20 s | +5 / +15 / +30 |
| Vulnerable road user | +5 |
| Approach and occupancy together | +10 |

SAFE 0–24, CAUTION 25–74, HIGH RISK 75–100. Scores rank attention, not probability.
"""
        )
        st.markdown(
            """
#### Hardware option
A table-top sensor node (Arduino + HC-SR04 + buzzer + LED + optional servo barrier) sends JSON
over serial. The app uses it as the approach input for live camera analysis and mirrors the risk
state back to the node. The sketch, wiring table and troubleshooting live in
`hardware/README.md`. It is a bench model, never real railway equipment.
"""
        )
    with right:
        st.markdown(
            """
#### Technology
Python 3.11+, Streamlit, OpenCV, Ultralytics YOLO (`yolo11n`), NumPy, Plotly, SQLite, pyserial
(optional), Pytest. The model loads once and is shared; the demo scene runs without it.
"""
        )
        st.markdown(
            """
#### Data and privacy
Frames are processed in memory and never uploaded. SQLite stores event metadata only — time,
risk, class, dwell, explanation — no images and no personal identifiers.
"""
        )
        st.warning(SAFETY_NOTICE)
        st.markdown(
            """
#### Future scope
Crossing-specific datasets and metrics, multi-camera correlation, a reviewed train interface,
barrier-state integration, operator acknowledgement, long-term trend reporting, and independent
functional-safety assessment before any real deployment.
"""
        )


if mode.startswith("Demo"):
    model_chip = ("simulated feed", "warn")
else:
    model_chip = (f"YOLO {detector.status}", "ok" if detector.ready else "warn")

topbar([
    ("hosted runtime" if cloud else "local runtime", "warn" if cloud else "info"),
    model_chip,
    ("sensor connected" if link.connected else "sensor idle", "ok" if link.connected else ""),
    ("zone valid" if not zone_error else "zone invalid", "ok" if not zone_error else "bad"),
])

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
