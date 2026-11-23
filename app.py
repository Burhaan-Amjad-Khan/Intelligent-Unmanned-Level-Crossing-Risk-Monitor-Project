import tempfile
import time
from pathlib import Path

import cv2
import pandas as pd
import streamlit as st

from alerts.alarm import Alarm
from alerts.notifications import alert_description
from config.settings import (
    ALERT_COOLDOWN_SECONDS,
    APP_TAGLINE,
    APP_TITLE,
    DEFAULT_CONFIDENCE,
    DEFAULT_ZONE,
    PROJECT_ID,
    SAFETY_NOTICE,
    is_cloud,
)
from dashboard.components import analytics, metric_row, risk_banner, status_pills
from dashboard.styles import inject_css
from database.db_manager import DatabaseManager
from detection.detector import YOLODetector
from detection.object_tracker import CentroidTracker
from monitoring.camera import VideoSource
from monitoring.danger_zone import parse_zone
from monitoring.video_processor import VideoProcessor
from risk_engine.risk_calculator import RiskCalculator
from simulation.scenarios import SCENARIOS, scenario

st.set_page_config(page_title=APP_TITLE, page_icon="LC", layout="wide", initial_sidebar_state="expanded")
inject_css()


@st.cache_resource
def services():
    return YOLODetector(), CentroidTracker(), VideoSource(), RiskCalculator(), Alarm(), DatabaseManager()


def init_state():
    if "last_assessment" not in st.session_state:
        st.session_state.last_assessment = RiskCalculator().assess([])
        st.session_state.running = False
        st.session_state.input_mode = "NONE"
        st.session_state.sim_objects = []
        st.session_state.sim_train = False
        st.session_state.sim_source = "NOT AVAILABLE"
        st.session_state.live_objects = []
        st.session_state.upload_path = None
        st.session_state.model_warmed = False


init_state()
detector, tracker, camera, calculator, alarm, db = services()
try:
    db.initialize()
except Exception as exc:
    st.error(f"Database could not be initialized: {exc}")

cloud = is_cloud()

with st.sidebar:
    st.markdown(
        f"""
        <div class="brand-mark">
          <div class="brand-kicker">{PROJECT_ID}</div>
          <p class="brand-title">Level-Crossing Risk Monitor</p>
          <div class="brand-sub">Provenance-aware visual awareness. Not operational control.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    page = st.radio(
        "Operations",
        ["Overview", "Live Monitor", "Risk", "Alerts & History", "Analytics", "Settings"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("DANGER ZONE")
    zone_text = st.text_area(
        "Normalized polygon (x,y; ...)",
        "; ".join(f"{x},{y}" for x, y in DEFAULT_ZONE),
        height=88,
    )
    try:
        zone = parse_zone(zone_text)
        zone_ok = True
    except ValueError as exc:
        st.error(str(exc))
        zone = DEFAULT_ZONE
        zone_ok = False
    confidence = st.slider("YOLO confidence", 0.10, 0.95, DEFAULT_CONFIDENCE, 0.05)
    alarm.muted = st.toggle("Mute audio", value=alarm.muted)
    st.divider()
    st.caption("LABELED SIMULATION")
    sim_name = st.selectbox("Scenario", list(SCENARIOS))
    if st.button("Run selected simulation", use_container_width=True, type="primary"):
        objs, train, source = scenario(sim_name)
        assessment = calculator.assess(objs, train, source)
        st.session_state.last_assessment = assessment
        st.session_state.input_mode = "SIMULATION"
        st.session_state.sim_objects = objs
        st.session_state.sim_train = train
        st.session_state.sim_source = source
        st.session_state.live_objects = []
        desc = alert_description(assessment, "SIMULATED INPUTS")
        try:
            db.record(assessment, objs, "SIMULATION", source, train, desc)
        except RuntimeError as exc:
            st.error(str(exc))
        if assessment.state == "HIGH RISK":
            alarm.beep(assessment.state, ALERT_COOLDOWN_SECONDS)
        st.success(f"Applied: {assessment.state}")
    st.caption("Simulations are stored as SIMULATION and never mixed with REAL_YOLO.")

assessment = st.session_state.last_assessment
events = []
try:
    events = db.history()
except Exception:
    events = []

yolo_label = "YOLO loaded" if detector.model else (detector.error or "YOLO idle until first live frame")
yolo_kind = "ok" if detector.model else ("warn" if detector.error else "")
audio_label = "Audio muted" if alarm.muted else ("Audio ready" if not alarm.error else "Audio unavailable")
audio_kind = "warn" if alarm.muted or alarm.error else "ok"
mode_kind = "ok" if st.session_state.input_mode in {"REAL VIDEO", "SIMULATION"} else ""

st.markdown(
    f"""
    <div class="hero">
      <div>
        <h1>{APP_TITLE}</h1>
        <p>{APP_TAGLINE}. {SAFETY_NOTICE}</p>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
status_pills(
    [
        (f"<strong>{PROJECT_ID}</strong>", ""),
        (f"Mode: {st.session_state.input_mode}", mode_kind),
        (yolo_label, yolo_kind),
        (audio_label, audio_kind),
        ("Cloud runtime" if cloud else "Local runtime", "warn" if cloud else "ok"),
        ("Zone valid" if zone_ok else "Zone invalid — using default", "ok" if zone_ok else "bad"),
    ]
)


def current_objects():
    if st.session_state.input_mode == "SIMULATION":
        return st.session_state.get("sim_objects", [])
    return st.session_state.get("live_objects", [])


if page == "Overview":
    risk_banner(assessment)
    objects = current_objects()
    metric_row(assessment, len(objects), any(x.get("in_zone") for x in objects), len(events))
    left, right = st.columns((1.15, 0.85), gap="large")
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.subheader("System status")
        st.json(
            {
                "input_mode": st.session_state.input_mode,
                "video_status": camera.description,
                "YOLO_status": detector.status if hasattr(detector, "status") else ("loaded" if detector.model else "not loaded"),
                "YOLO_detail": detector.error or "ready",
                "audio": "muted" if alarm.muted else (alarm.error or "enabled"),
                "runtime": "streamlit-cloud" if cloud else "local",
            }
        )
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.subheader("How to use")
        st.markdown(
            """
            1. Keep the danger-zone polygon in normalized coordinates.
            2. Use **Live Monitor** with a webcam (local) or an uploaded video.
            3. Use sidebar simulations to demonstrate SAFE / CAUTION / HIGH RISK without hardware.
            4. Treat the score as attention priority, never as accident probability.
            """
        )
        if cloud:
            st.warning("Streamlit Cloud cannot open a webcam. Upload a video file, or run locally for camera input.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.warning("Risk score is a transparent prioritization rule, not a validated probability of an accident.")

elif page == "Live Monitor":
    st.subheader("Live Monitor")
    st.caption("Live sources use REAL_YOLO only. Simulations never appear as real video detections.")
    options = ["Upload video"] if cloud else ["Webcam", "Upload video"]
    source_type = st.radio("Input", options, horizontal=True)
    if cloud:
        st.info("Webcam capture is disabled on Streamlit Cloud. Upload MP4/AVI/MOV/MKV footage instead.")
    upload = st.file_uploader("Upload a video", type=["mp4", "avi", "mov", "mkv"]) if source_type == "Upload video" else None
    cam_index = st.number_input("Webcam index", 0, 10, 0, disabled=source_type != "Webcam") if not cloud else 0

    start_col, pause_col, stop_col, warm_col = st.columns(4)
    if warm_col.button("Preload YOLO", use_container_width=True):
        with st.spinner("Loading Ultralytics weights (first run may download yolo11n.pt)..."):
            ok = detector.load()
        if ok:
            st.session_state.model_warmed = True
            st.success("YOLO model loaded.")
        else:
            st.error(detector.error)

    if start_col.button("Start", use_container_width=True, type="primary"):
        src = cam_index
        if source_type == "Upload video":
            if not upload:
                st.error("Choose a video file before starting.")
                src = None
            else:
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=Path(upload.name).suffix)
                tmp.write(upload.getbuffer())
                tmp.close()
                st.session_state.upload_path = tmp.name
                src = tmp.name
        if src is not None:
            st.session_state.running = camera.open(src)
            if not st.session_state.running:
                st.error(camera.description)
    if pause_col.button("Pause", use_container_width=True):
        st.session_state.running = False
    if stop_col.button("Stop", use_container_width=True):
        st.session_state.running = False
        camera.release()

    st.caption(f"Camera: {camera.description}")
    if detector.error and not detector.model:
        st.error(detector.error)

    frame_box = st.empty()
    details = st.empty()
    train = st.toggle("Manual train-approach input (MANUAL INPUT)", value=False, key="manual_train")

    if st.session_state.running:
        ok, frame = camera.read()
        if ok:
            output, objects = VideoProcessor(detector, tracker).process(frame, zone, confidence)
            assessment = calculator.assess(objects, train, "MANUAL INPUT" if train else "NOT AVAILABLE")
            st.session_state.last_assessment = assessment
            st.session_state.input_mode = "REAL VIDEO"
            st.session_state.live_objects = objects
            desc = alert_description(assessment, "REAL YOLO + MANUAL INPUT")
            try:
                if assessment.state != "SAFE":
                    db.record_alert_once(
                        assessment,
                        objects,
                        "REAL VIDEO",
                        "MANUAL INPUT" if train else "NOT AVAILABLE",
                        train,
                        desc,
                        ALERT_COOLDOWN_SECONDS,
                    )
            except RuntimeError as exc:
                st.error(str(exc))
            if assessment.state == "HIGH RISK":
                alarm.beep("high-risk", ALERT_COOLDOWN_SECONDS)
            rgb = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
            frame_box.image(rgb, channels="RGB", use_container_width=True)
            if objects:
                details.dataframe(pd.DataFrame(objects), use_container_width=True, hide_index=True)
            else:
                details.info("No supported objects in this frame (person, bicycle, car, motorcycle, bus, truck, train).")
            time.sleep(0.08)
            st.rerun()
        else:
            st.session_state.running = False
            st.warning(camera.description)

elif page == "Risk":
    risk_banner(assessment)
    objects = current_objects()
    metric_row(assessment, len(objects), any(x.get("in_zone") for x in objects), len(events))
    source = st.session_state.get("sim_source", "NOT AVAILABLE") if st.session_state.input_mode == "SIMULATION" else "MANUAL INPUT / NOT AVAILABLE"
    left, right = st.columns(2)
    with left:
        st.subheader("Input provenance")
        st.json(
            {
                "mode": st.session_state.input_mode,
                "train_source": source,
                "train_active": bool(st.session_state.get("sim_train")) if st.session_state.input_mode == "SIMULATION" else bool(st.session_state.get("manual_train")),
                "note": "No train signal is fabricated. Simulation is explicitly labeled.",
            }
        )
    with right:
        st.subheader("Rule summary")
        st.markdown(
            """
            - **SAFE (0):** zone clear, no approach warning
            - **CAUTION (30):** approach warning, zone clear
            - **CAUTION (50+):** object in zone; dwell time adds weight
            - **HIGH RISK (80+):** approach active and zone occupied
            """
        )
    if objects:
        st.dataframe(pd.DataFrame(objects), use_container_width=True, hide_index=True)

elif page == "Alerts & History":
    st.subheader("Event history")
    filt = st.selectbox("Severity", ["All", "SAFE", "CAUTION", "HIGH RISK"])
    rows = db.history(risk=filt)
    if rows:
        frame = pd.DataFrame(rows)
        show = [c for c in ["timestamp", "risk_level", "risk_score", "input_mode", "object_class", "zone_status", "train_source", "alert_description"] if c in frame.columns]
        st.dataframe(frame[show], use_container_width=True, hide_index=True)
    else:
        st.info("No events recorded yet.")
    if st.button("Test audible warning"):
        played = alarm.beep("test", 0)
        st.info(alarm.error or ("Test tone requested." if played else "Tone skipped (muted or cooldown)."))

elif page == "Analytics":
    st.subheader("Analytics")
    analytics(events)

else:
    st.subheader("Settings and safety boundaries")
    st.markdown(
        """
        Configure the video source on **Live Monitor**. Confidence and the danger-zone polygon live in the sidebar.
        Ultralytics downloads `yolo11n.pt` on first live inference when the network is available.
        """
    )
    st.code("streamlit run app.py", language="bash")
    st.markdown("**Streamlit Cloud**")
    st.markdown(
        """
        - Main file: `app.py`
        - Python: 3.11 (`runtime.txt`)
        - APT packages: `packages.txt` (headless OpenCV libs)
        - Webcam is unavailable; use uploaded video or simulations
        - CPU PyTorch index is declared in `requirements.txt`
        """
    )
    st.error(SAFETY_NOTICE)
