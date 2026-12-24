"""Streamlit entry point for the Intelligent Unmanned Level-Crossing Risk Monitor."""

from __future__ import annotations

import base64
import os
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st

from alerts.alarm import Alarm, tone_wav
from config.settings import (
    ALERT_COOLDOWN_SECONDS,
    APP_TITLE,
    APP_VERSION,
    CONFIDENCE_DEFAULT,
    CONFIDENCE_RANGE,
    DEFAULT_ZONE,
    EVENT_REPEAT_SECONDS,
    FRAME_INTERVAL_SECONDS,
    HISTORY_LIMIT,
    MODEL_NAME,
    PREDICTION_HORIZON_SECONDS,
    PROJECT_ID,
    SAFETY_NOTICE,
    ZONE_PRESETS,
    is_cloud,
)
from dashboard.charts import (
    approach_donut,
    dwell_histogram,
    events_by_hour,
    risk_landscape_3d,
)
from dashboard.components import (
    analytics,
    empty_stage,
    history_table,
    kpi_grid,
    mission_clock,
    objects_list,
    page_intro,
    pipeline_flow,
    provenance,
    risk_panel,
    safety_strip,
    session_trend,
    stage_block,
    telemetry,
    topbar,
    zone_3d_scene,
)
from dashboard.styles import inject_css
from database.db_manager import DatabaseManager
from detection.detector import YOLODetector
from detection.fallback_detector import MotionAnalyzer
from detection.object_tracker import IouTracker
from hardware.serial_link import HardwareLink, available_ports
from monitoring.camera import VideoSource
from monitoring.danger_zone import parse_zone, zone_preview
from monitoring.sample_clip import sample_clip_path
from monitoring.stream_worker import StreamWorker, encode_frame
from monitoring.video_processor import VideoProcessor
from risk_engine.risk_calculator import RiskCalculator
from simulation.demo_feed import SCENARIOS, DemoFeed
from tools.event_report import build_event_report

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
state.setdefault("worker", None)
state.setdefault("temp_path", None)
state.setdefault("source_name", None)
state.setdefault("frames", 0)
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
state.setdefault("custom_zone", None)
state.setdefault("picked_points", [])

cloud = is_cloud()
mode_options = ["Demo scene (simulated)"] + ([] if cloud else ["Webcam"]) + ["Video file"]


@st.cache_data(show_spinner=False)
def _picker_canvas(scenario_name: str | None, width: int) -> np.ndarray:
    """Reference frame for the interactive zone picker (cached; cheap to reuse)."""
    if scenario_name:
        scenario = SCENARIOS[scenario_name]
        feed = DemoFeed(scenario_name)
        frame = feed.frame_at(scenario.duration * 0.45).frame
    else:
        frame = DemoFeed(list(SCENARIOS)[0]).frame_at(6.0).frame
    scale = width / frame.shape[1]
    return cv2.resize(frame, (width, max(1, int(frame.shape[0] * scale))),
                      interpolation=cv2.INTER_AREA)


# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(
        '<div class="side-brand"><div class="mark">LC</div><div>'
        '<div class="name">Crossing Risk Monitor</div>'
        f'<div class="meta">{PROJECT_ID} · v{APP_VERSION}</div></div></div>',
        unsafe_allow_html=True,
    )
    page = st.radio("Navigation", ["Mission monitor", "Events & analytics", "Project dossier"],
                    key="page", label_visibility="collapsed")

    st.markdown('<div class="side-label">Video source</div>', unsafe_allow_html=True)
    mode = st.radio("Video source", mode_options, label_visibility="collapsed")
    scenario_name, upload, cam_index = list(SCENARIOS)[0], None, 0
    if mode.startswith("Demo"):
        scenario_name = st.selectbox("Demonstration scenario", list(SCENARIOS))
        st.caption(SCENARIOS[scenario_name].brief)
    elif mode == "Video file":
        upload = st.file_uploader("Upload a video", type=["mp4", "avi", "mov", "mkv", "webm"])
        sample = sample_clip_path()
        if st.button("Use built-in sample clip", width="stretch", disabled=sample is None,
                     help="Plays the level-crossing camera footage bundled with the project "
                          "(a real 4K crossing clip, analysed at reduced resolution)."):
            state.use_sample_clip = True
            st.rerun()
        if upload is not None:
            state.use_sample_clip = False
        if state.get("use_sample_clip") and sample is not None:
            st.caption("Built-in sample clip selected — press Start.")
        st.caption("MP4 / AVI / MOV / MKV / WEBM · plays as a loop with real analysis. "
                   "4K clips are downscaled automatically and scored at up to 12 fps, "
                   "so playback stays smooth even on a laptop.")
    else:
        cam_index = st.number_input("Camera index", min_value=0, max_value=10, value=0, step=1)

    if cloud:
        st.caption("Hosted runtime: no host webcam. Use a video file or the demo scene.")
    if not mode.startswith("Demo"):
        if detector.ready:
            st.caption(f"YOLO {MODEL_NAME} loaded · {detector.status}")
        elif state.get("analyzer_kind") == "motion":
            st.caption("Motion fallback active — OpenCV analysis is running because "
                       "YOLO could not start. Details under Start.")
        elif st.button("Load YOLO model", width="stretch",
                       help="Downloads the nano weights on first use."):
            with st.spinner("Loading YOLO weights…"):
                detector.load()
            st.rerun()
        if detector.error:
            st.caption(detector.error)

    st.markdown('<div class="side-label">Danger zone</div>', unsafe_allow_html=True)
    preset_name = st.selectbox("Zone preset", list(ZONE_PRESETS),
                               key="zone_preset", on_change=lambda: state.update(
                                   custom_zone=None, picked_points=[]))
    preset_text = "; ".join(f"{x:.2f},{y:.2f}" for x, y in ZONE_PRESETS[preset_name])
    zone_text = st.text_area(
        "Polygon points (x,y; …)",
        value=preset_text,
        height=80,
        key=f"zone_{preset_name.replace(' ', '_')}",
        help="Normalized frame coordinates from 0 to 1, three or more points.",
    )

    # ---- interactive zone picker: click points on a reference frame ----------------
    with st.expander("Pick points by clicking"):
        try:
            from streamlit_image_coordinates import streamlit_image_coordinates
        except Exception:
            streamlit_image_coordinates = None
        if streamlit_image_coordinates is None:
            st.caption("Optional: `pip install streamlit-image-coordinates` enables "
                       "click-to-draw zone editing.")
        else:
            picker_width = 520
            canvas = _picker_canvas(scenario_name if mode.startswith("Demo") else None,
                                    picker_width)
            canvas_h, canvas_w = canvas.shape[:2]
            click = streamlit_image_coordinates(canvas, width=picker_width,
                                                key=f"zone_pick_{len(state.picked_points)}")
            if click and isinstance(click, dict) and "x" in click:
                x_norm = min(1.0, max(0.0, click["x"] / canvas_w))
                y_norm = min(1.0, max(0.0, click["y"] / canvas_h))
                state.picked_points.append((round(x_norm, 4), round(y_norm, 4)))
                st.rerun()
            if state.picked_points:
                listing = " ".join(f"({x:.2f},{y:.2f})" for x, y in state.picked_points)
                st.caption(f"Picked {len(state.picked_points)} point(s): {listing}")
                buttons = st.columns(3)
                if buttons[0].button("Undo last", width="stretch"):
                    state.picked_points.pop()
                    st.rerun()
                if buttons[1].button("Clear", width="stretch"):
                    state.picked_points = []
                    st.rerun()
                if buttons[2].button("Apply zone", type="primary", width="stretch",
                                     disabled=len(state.picked_points) < 3):
                    state.custom_zone = list(state.picked_points)
                    st.toast("Custom danger zone applied.", icon="✅")
                    st.rerun()
            else:
                st.caption("Click on the frame to add zone corners. Three or more points, "
                           "then press Apply. Order them around the crossing.")

    zone, zone_error = None, None
    if state.custom_zone:
        try:
            zone = parse_zone("; ".join(f"{x},{y}" for x, y in state.custom_zone))
            st.caption("Custom picked zone is active — change the preset or reset below "
                       "to use typed points.")
            if st.button("Reset to preset zone", width="stretch"):
                state.custom_zone = None
                state.picked_points = []
                st.rerun()
        except ValueError as exc:
            zone_error = str(exc)
    if zone is None:
        try:
            zone = parse_zone(zone_text)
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
    if demo:
        model_chip_value, model_chip_tone = "simulated feed", "warn"
    elif st.session_state.get("analyzer_kind") == "motion":
        model_chip_value, model_chip_tone = "motion fallback · OpenCV", "warn"
    else:
        model_chip_value = f"yolo11n · {detector.status}"
        model_chip_tone = "ok" if detector.ready else "warn"
    page_intro(
        "Mission monitor",
        "Annotated frames, danger-zone occupancy, a 5 s approach forecast and an explained "
        "risk level for the current frame.",
    )
    telemetry([
        ("Source", source_short, "" if demo else "info"),
        ("Model", model_chip_value, model_chip_tone),
        ("Approach sensor", "connected" if link.connected else "not connected",
         "ok" if link.connected else ""),
        ("Danger zone", f"{len(zone)} points" + (" · picked" if state.custom_zone else ""),
         "ok" if not zone_error else "bad"),
        ("Motion forecast", f"{PREDICTION_HORIZON_SECONDS:.0f}s horizon", "info"),
    ])

    def stop_monitor(reset_stats: bool = True):
        worker = st.session_state.get("worker")
        if isinstance(worker, StreamWorker):
            worker.stop()
        st.session_state.worker = None
        monitor = st.session_state.get("monitor")
        if isinstance(monitor, VideoSource):
            monitor.release()
        st.session_state.monitor = None
        st.session_state.processor = None
        st.session_state.running = False
        st.session_state.last_log = None
        st.session_state.last_tick = None
        st.session_state.tone = None
        if reset_stats:
            st.session_state.fps = 0.0
            st.session_state.frames = 0
        temp_path = st.session_state.get("temp_path")
        if temp_path:
            try:
                Path(temp_path).unlink(missing_ok=True)
            except OSError:
                pass
        st.session_state.temp_path = None
        if link.connected:
            link.alert("SAFE")
            st.session_state.last_hw_alert = "SAFE"

    def start_monitor():
        st.session_state.notice = None
        st.session_state.hw_message = None
        stop_monitor()
        if demo:
            st.session_state.monitor = DemoFeed(scenario_name)
            st.session_state.processor = VideoProcessor(
                detector=detector, tracker=IouTracker(), calculator=calculator)
            st.session_state.analyzer_kind = "simulated"
            st.session_state.source_key = source_signature
            st.session_state.running = True
            st.session_state.last_frame = None
            st.session_state.assessment = calculator.assess([])
            st.session_state.objects = []
            st.session_state.session_events = 0
            return

        source = VideoSource()
        if mode == "Video file":
            path = None
            if upload is not None:
                suffix = Path(upload.name).suffix.lower() or ".mp4"
                target = Path(tempfile.gettempdir()) / f"crossing_{uuid.uuid4().hex[:10]}{suffix}"
                try:
                    target.write_bytes(upload.getvalue())
                    st.session_state.temp_path = str(target)
                    path = str(target)
                except OSError as exc:
                    st.session_state.notice = f"Could not save the uploaded clip: {exc}"
                    return
                st.session_state.source_name = upload.name
            elif st.session_state.get("use_sample_clip"):
                sample = sample_clip_path()
                if sample is None:
                    st.session_state.notice = ("The built-in sample clip is not available "
                                               "in this copy of the project.")
                    return
                path = str(sample)
                st.session_state.source_name = "built-in sample clip"
            else:
                st.session_state.notice = ("Choose a video file in the sidebar — or press "
                                           "“Use built-in sample clip” — before starting.")
                return
            if not source.open(path):
                st.session_state.notice = source.description
                return
            source.description = f"Playing {st.session_state.source_name}"
            source_label = "LIVE YOLO (REAL VIDEO)"
        else:
            if not source.open(int(cam_index)):
                st.session_state.notice = source.description
                return
            st.session_state.source_name = f"Webcam {int(cam_index)}"
            source_label = "LIVE YOLO (REAL CAMERA)"

        with st.spinner("Loading YOLO weights (the first run downloads the model)…"):
            analyser = detector if detector.load() else None
        if analyser is None:
            # Torch blocked (WinError 4551), missing weights, no download — the session
            # still works: OpenCV motion analysis feeds the same pipeline instead.
            analyser = MotionAnalyzer()
            st.session_state.analyzer_kind = "motion"
            st.session_state.notice = (
                "YOLO could not start on this machine, so the app switched to motion-based "
                "fallback analysis: moving road users are boxed and tracked with OpenCV, "
                "classes are size-based estimates and parked objects are not seen. "
                f"{detector.error or ''}"
            )
        else:
            st.session_state.analyzer_kind = "yolo"

        use_sensor = bool(st.session_state.get("use_hardware"))

        def approach_provider():
            """Runs on the worker thread, so it must never touch Streamlit."""
            if not use_sensor or not link.connected:
                return False, "NO TRAIN FEED", None
            reading = link.poll()
            if reading.error:
                return False, "NO TRAIN FEED", reading
            return bool(reading.approach), "HARDWARE SENSOR", reading

        processor = VideoProcessor(detector=analyser, tracker=IouTracker(),
                                   calculator=calculator)
        worker = StreamWorker(source, processor, zone, confidence=confidence,
                              source_label=source_label, approach_provider=approach_provider)
        st.session_state.monitor = source
        st.session_state.processor = processor
        st.session_state.worker = worker
        st.session_state.source_key = source_signature
        st.session_state.running = True
        st.session_state.last_frame = None
        st.session_state.fps = 0.0
        st.session_state.frames = 0
        st.session_state.assessment = calculator.assess([])
        st.session_state.objects = []
        st.session_state.session_events = 0
        worker.start()

    def mirror_hardware(state_name):
        if link.connected and st.session_state.get("last_hw_alert") != state_name:
            link.alert(state_name)
            st.session_state.last_hw_alert = state_name

    def log_entry(assessment, objects, transitions, approach):
        if db_error:
            return
        objects = list(objects)
        if demo:
            label = "Demo scene (simulated)"
        else:
            label = "Uploaded video" if mode == "Video file" else "Live camera"
        if approach and link.connected:
            label = f"{label} + sensor"
        try:
            for transition in transitions:
                db.add_event(
                    assessment, event_type=transition["kind"], source=label,
                    objects=objects, approach=approach,
                    detail=f"{str(transition['label']).title()} #{transition['track_id']}",
                )
                st.session_state.session_events += 1
            signature = (assessment.state,
                         tuple(sorted(obj["label"] for obj in objects if obj["in_zone"])))
            previous = st.session_state.last_log
            now = time.monotonic()
            changed = previous is None or previous[0][0] != signature[0]
            repeat = (assessment.state != "SAFE" and previous is not None
                      and now - previous[1] >= EVENT_REPEAT_SECONDS)
            if changed or repeat:
                db.add_event(assessment, event_type="RISK", source=label,
                             objects=objects, approach=approach)
                st.session_state.last_log = (signature, now)
                st.session_state.session_events += 1
        except Exception as exc:
            st.session_state.notice = f"Could not save the event: {exc}"

    def next_demo_result():
        monitor = st.session_state.monitor
        processor = st.session_state.processor
        if not isinstance(monitor, DemoFeed) or processor is None:
            return None
        packet = monitor.step()
        return processor.process(
            packet.frame, zone, detections=packet.detections,
            approach=packet.approach, approach_source="SIMULATED FEED",
            source_label="DEMO SCENE (SIMULATED)", now=time.monotonic(),
        )

    def record_trend() -> None:
        """Keep a short session history of the risk score for the live trace."""
        trend = st.session_state.setdefault("trend", [])
        trend.append((datetime.now(), int(st.session_state.assessment.score),
                      st.session_state.assessment.state))
        if len(trend) > 180:
            del trend[: len(trend) - 180]

    def pull_worker_frames():
        """Copy whatever the background pipeline produced; this never waits for inference."""
        worker = st.session_state.worker
        if not isinstance(worker, StreamWorker):
            return
        for record in worker.drain():
            log_entry(record.assessment, record.objects, record.transitions, record.approach)
            st.session_state.assessment = record.assessment
            st.session_state.objects = list(record.objects)
            st.session_state.approach_flag = bool(record.approach)
            if record.sensor is not None:
                st.session_state.sensor = record.sensor
            mirror_hardware(record.assessment.state)
        snapshot = worker.snapshot()
        if snapshot.jpeg:
            st.session_state.last_frame = snapshot.jpeg
        if snapshot.frames:
            st.session_state.frames = snapshot.frames
        if snapshot.fps:
            st.session_state.fps = snapshot.fps
        if worker.running:
            record_trend()
        if not worker.running:
            # End of clip or a capture failure: refresh the whole page so the controls and
            # the message match the stopped state instead of waiting for the next click.
            if worker.error and not st.session_state.notice:
                st.session_state.notice = worker.error
            stop_monitor(reset_stats=False)
            st.rerun(scope="app")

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
        frames = "uploaded video file" if mode == "Video file" else "live webcam"
        if st.session_state.get("analyzer_kind") == "motion":
            detections = "motion fallback (OpenCV, not a neural model)"
        else:
            detections = "genuine YOLO output"
        return [f"Frames: {frames}",
                f"Detections: {detections}",
                f"Approach: {sensor_text}{distance}"]

    if st.session_state.running and st.session_state.source_key != source_signature:
        start_monitor()

    # Controls stay outside the ticking fragment: a button that is rebuilt several times a
    # second cannot be clicked reliably, which is what made Start and Stop feel broken.
    controls = st.columns([0.85, 0.85, 3.2], vertical_alignment="center")
    if controls[0].button("Start" if not st.session_state.running else "Restart",
                          type="primary", width="stretch"):
        start_monitor()
        # The header and telemetry above were drawn before the pipeline existed.
        st.rerun()
    if controls[1].button("Stop", width="stretch", disabled=not st.session_state.running):
        stop_monitor()
        st.rerun()
    with controls[2]:
        if st.session_state.running:
            st.markdown(
                '<div class="live-line"><span class="live-dot"></span>'
                f"streaming · {source_short.lower()}</div>",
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

    @st.fragment(run_every=FRAME_INTERVAL_SECONDS if st.session_state.running else None,
                 key="live-view")
    def live_view():
        if st.session_state.running and not demo:
            pull_worker_frames()
        elif st.session_state.running:
            result = next_demo_result()
            if result is not None and result.frame is not None:
                log_entry(result.assessment, result.objects, result.transitions, result.approach)
                st.session_state.last_frame = encode_frame(result.frame)
                st.session_state.assessment = result.assessment
                st.session_state.objects = result.objects
                st.session_state.approach_flag = bool(result.approach)
                st.session_state.frames += 1
                now = time.monotonic()
                previous = st.session_state.last_tick
                if previous:
                    instantaneous = 1.0 / max(1e-3, now - previous)
                    st.session_state.fps = (0.75 * st.session_state.fps + 0.25 * instantaneous
                                            if st.session_state.fps else instantaneous)
                st.session_state.last_tick = now
                mirror_hardware(result.assessment.state)
                record_trend()

        video_col, side_col = st.columns([1.7, 1], gap="medium")
        with video_col:
            if st.session_state.last_frame is not None:
                payload = base64.b64encode(st.session_state.last_frame).decode("ascii")
                stage_block(
                    payload,
                    running=bool(st.session_state.running),
                    source=source_short,
                    fps=float(st.session_state.fps or 0.0),
                    confidence=confidence,
                    zone_points=len(zone),
                    model="simulated feed" if demo else "YOLO yolo11n",
                )
                note = (caption_text() if st.session_state.running
                        else "Stopped · last processed frame retained")
                st.markdown(f'<div class="stage-note">{note}</div>', unsafe_allow_html=True)
            else:
                title, message = empty_message()
                empty_stage(title, message)
        with side_col:
            risk_panel(st.session_state.assessment)
            objects = st.session_state.objects
            in_zone = [obj for obj in objects if obj["in_zone"]]
            closing = [obj for obj in objects if obj.get("approaching")]
            longest = max((obj["dwell"] for obj in in_zone), default=0.0)
            kpi_grid([
                ("Tracked", len(objects), "road users in frame"),
                ("In zone", len(in_zone), "inside the danger zone"),
                ("Approaching", len(closing), "moving towards the zone"),
                ("Longest dwell", f"{longest:.1f}s", "continuous occupancy"),
                ("Session events", st.session_state.session_events, "saved to SQLite"),
            ], columns=2)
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

    live_view()

    # Below the ticking fragment: frame export and the awareness panel. The export button
    # is rebuilt on full reruns only — a download widget re-rendered five times a second
    # was costly. The awareness panel runs as a slower fragment so the 3D twin stays
    # live without competing with the 5 Hz video refresh.
    if st.session_state.last_frame is not None:
        stamp = time.strftime("%Y%m%d_%H%M%S")
        actions = st.columns([0.3, 3])
        actions[0].download_button(
            "Save frame (JPG)", st.session_state.last_frame,
            file_name=f"crossing_frame_{stamp}.jpg", mime="image/jpeg",
            help="Downloads the annotated frame currently displayed.",
        )

    @st.fragment(run_every=1.2 if st.session_state.running else None, key="awareness-view")
    def awareness_view():
        st.markdown(
            '<div class="section-label">Zone digital twin · interactive 3D situational '
            "awareness</div>", unsafe_allow_html=True)
        twin_cols = st.columns([1.5, 1], gap="medium")
        with twin_cols[0]:
            st.caption("Drag to orbit, scroll to zoom, hover any model for its data — use the "
                       "view presets below. Boom barriers and the signal head follow the live "
                       "risk state; dashed amber rays forecast who is closing in, with the "
                       "time-to-zone-entry.")
            zone_3d_scene(zone, st.session_state.objects,
                          bool(st.session_state.get("approach_flag")),
                          state=st.session_state.assessment.state)
        with twin_cols[1]:
            st.markdown('<div class="section-label">Session risk trace</div>',
                        unsafe_allow_html=True)
            st.caption("Risk score through the current session, with the caution (25) and "
                       "high-risk (75) thresholds marked.")
            session_trend(st.session_state.get("trend") or [])

    awareness_view()


def render_history():
    rows, summary = [], {"total": 0, "by_risk": {}, "zone_entries": 0, "last": None}
    if not db_error:
        try:
            rows = db.history(limit=HISTORY_LIMIT)
            summary = db.summary()
        except Exception as exc:
            st.error(f"Event history could not be read: {exc}")

    page_intro(
        "Events & analytics",
        "Every risk state change and danger-zone crossing, stored in the local SQLite database.",
    )
    kpi_grid([
        ("Events recorded", summary["total"], "risk states and transitions"),
        ("HIGH RISK", summary["by_risk"].get("HIGH RISK", 0), "highest priority states"),
        ("CAUTION", summary["by_risk"].get("CAUTION", 0), "attention states"),
        ("Zone entries", summary["zone_entries"], "road users entering the zone"),
    ], columns=4)

    st.markdown('<div class="section-label">Filters</div>', unsafe_allow_html=True)
    filters = st.columns([1, 1, 2, 1])
    risk_filter = filters[0].selectbox("Risk level", ["All", "SAFE", "CAUTION", "HIGH RISK"])
    source_filter = filters[1].selectbox("Source", ["All"] + sorted({row["source"] for row in rows}))
    approach_filter = filters[2].selectbox("Approach input", ["All", "With approach", "Camera-only"])
    search = filters[3].text_input("Search objects or explanation",
                                   placeholder="car, pedestrian, dwell…")

    def matches_approach(row) -> bool:
        if approach_filter == "All":
            return True
        flagged = bool(row.get("approach"))
        return flagged if approach_filter == "With approach" else not flagged

    filtered = [
        row for row in rows
        if (risk_filter == "All" or row["risk_level"] == risk_filter)
        and (source_filter == "All" or row["source"] == source_filter)
        and matches_approach(row)
        and (not search or search.lower() in f"{row['objects']} {row['reason']}".lower())
    ]
    shown = (summary["last"] or "—").replace("T", " ")
    st.caption(f"{len(filtered)} of {len(rows)} stored events shown · last event {shown}")
    history_table(filtered)

    exports = st.columns([1, 1, 4])
    exports[0].download_button(
        "Download CSV",
        pd.DataFrame(filtered).to_csv(index=False).encode("utf-8") if filtered else b"",
        file_name="crossing_events.csv",
        mime="text/csv",
    )
    exports[1].download_button(
        "Download PDF report",
        build_event_report(
            filtered,
            source_note=f"risk={risk_filter}, source={source_filter}, approach={approach_filter}",
        ),
        file_name="crossing_event_report.pdf",
        mime="application/pdf",
        help="A shareable summary of the filtered events (up to 120 rows).",
    )
    with exports[2]:
        confirm_clear = st.checkbox("I understand this permanently deletes the stored events",
                                    key="confirm_clear")
        if st.button("Clear all events", disabled=not confirm_clear or db_error is not None):
            try:
                db.clear()
                st.toast("Event history cleared.", icon="🗑️")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not clear the event history: {exc}")

    st.markdown('<div class="section-label">Analytics</div>', unsafe_allow_html=True)
    analytics(filtered)
    trend = st.columns(2)
    with trend[0]:
        events_by_hour(filtered)
    with trend[1]:
        approach_donut(filtered)
    dwell_histogram(filtered)
    risk_landscape_3d(filtered)


def render_about():
    page_intro("Project dossier", f"{APP_TITLE} · {PROJECT_ID} · v{APP_VERSION}")
    safety_strip(SAFETY_NOTICE)
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        st.markdown(
            '<div class="dossier">'
            "<h4>Mission objective</h4>"
            "<p>Demonstrate automated visual situational awareness at an unmanned level "
            "crossing: detect road users near the track, decide whether they occupy a "
            "configurable danger zone, forecast who is closing in, and report an explained "
            "risk level with a full event trail. The system is a demonstration prototype "
            "and never interfaces with railway signalling or barriers.</p>"
            "<h4>Processing pipeline</h4>"
            f"{pipeline_flow()}"
            "<h4>How a frame is processed</h4>"
            "<ol>"
            "<li>A frame arrives from a webcam, an uploaded clip, or the generated demo scene.</li>"
            "<li>YOLO detects person, bicycle, car, motorcycle, bus and truck "
            "(nano model, CPU friendly). If the model cannot run on the machine — for "
            "example Windows Smart App Control blocking PyTorch — an OpenCV motion-analysis "
            "fallback keeps the pipeline alive and is honestly labelled in the "
            "interface.</li>"
            "<li>An IoU tracker keeps a stable ID per road user across frames and logs its "
            "ground-point path.</li>"
            "<li>The ground contact point of each box is tested against the zone polygon.</li>"
            "<li>Entry and exit are timestamped and dwell time inside the zone is measured.</li>"
            f"<li>A velocity fitted to each track's recent path is projected "
            f"{PREDICTION_HORIZON_SECONDS:.0f} s ahead; road users forecast to cross into the "
            "zone are flagged with an ETA arrow.</li>"
            "<li>The rule engine returns SAFE / CAUTION / HIGH RISK with a score and explicit "
            "factors.</li>"
            "<li>The annotated frame and the 3D twin are displayed, events go to SQLite, and "
            "an optional tone sounds.</li>"
            "</ol>"
            "<h4>Risk weights</h4>"
            "<table><tr><th>Factor</th><th>Weight</th></tr>"
            "<tr><td>Approach input active</td><td>35</td></tr>"
            "<tr><td>Road users inside the zone</td><td>45 + 5 per extra user</td></tr>"
            "<tr><td>Occupancy 4 / 10 / 20 s</td><td>+5 / +15 / +30</td></tr>"
            "<tr><td>Vulnerable road user</td><td>+5</td></tr>"
            "<tr><td>Road users moving towards the zone</td><td>25 + 5 per extra "
            "(up to 4 objects)</td></tr>"
            "<tr><td>Approach input and occupancy together</td><td>+10</td></tr>"
            "<tr><td>Approach input while traffic closes on the zone</td><td>+5</td></tr>"
            "</table>"
            "<p>SAFE 0–24 · CAUTION 25–74 · HIGH RISK 75–100. Scores rank attention, "
            "not probability.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            '<div class="dossier">'
            "<h4>Specification</h4>"
            '<div class="spec-grid">'
            '<div class="spec"><b>Detection</b><span>YOLO yolo11n · 6 road-user classes</span></div>'
            '<div class="spec"><b>Forecast</b><span>5 s time-to-zone ETA per track</span></div>'
            '<div class="spec"><b>Tracking</b><span>IoU tracker · ground-point history</span></div>'
            '<div class="spec"><b>Storage</b><span>SQLite event log · CSV / PDF export</span></div>'
            '<div class="spec"><b>Hardware</b><span>Arduino Nano · HC-SR04 · 2× IR · '
            'buzzer · LEDs</span></div>'
            '<div class="spec"><b>Runtime</b><span>Python 3.11+ · OpenCV · Streamlit</span></div>'
            "</div>"
            "<h4>Hardware option</h4>"
            "<p>A table-top sensor node built around an <b>Arduino Nano</b> — HC-SR04 "
            "approach rangefinder, two IR break-beam sensors (arrive / exit), a buzzer, "
            "green / amber / red status LEDs and a barrier-arm switch — streams JSON "
            "telemetry over USB at 115200 baud. The app uses it as the approach input for "
            "any source and mirrors the live risk state back to the node: SAFE lights the "
            "green LED, CAUTION slow-beeps the amber, HIGH RISK sounds the horn and blinks "
            "the red. The firmware is <code>hardware/firmware/level_crossing_nano.ino</code>; "
            "the wiring table with resistor values and the bench test plan live in "
            "<code>hardware/WIRING.md</code>, and the serial protocol in "
            "<code>hardware/PROTOCOL.md</code>. It is a bench model, never real railway "
            "equipment.</p>"
            "<h4>Danger-zone editing</h4>"
            "<p>Choose a preset, type normalized polygon points, or expand <i>Pick points by "
            "clicking</i> and click corners directly on a reference frame — useful for "
            "matching the camera view to a real crossing.</p>"
            "<h4>Data and privacy</h4>"
            "<p>Frames are processed in memory and never uploaded. SQLite stores event metadata "
            "only — time, risk, class, dwell, explanation — no images and no personal "
            "identifiers. Application logs stay in <code>data/logs/</code> and never leave "
            "the machine.</p>"
            "<h4>Future scope</h4>"
            "<p>Crossing-specific datasets and metrics, multi-camera correlation, a reviewed "
            "train interface, barrier-state integration, operator acknowledgement, long-term "
            "trend reporting, and independent functional-safety assessment before any real "
            "deployment.</p>"
            "</div>",
            unsafe_allow_html=True,
        )


if page != "Mission monitor":
    background_worker = st.session_state.get("worker")
    if isinstance(background_worker, StreamWorker):
        background_worker.stop()
    st.session_state.worker = None
    st.session_state.running = False

if mode.startswith("Demo"):
    model_chip = ("simulated feed", "warn")
elif st.session_state.get("analyzer_kind") == "motion":
    model_chip = ("motion fallback · OpenCV", "warn")
else:
    model_chip = (f"YOLO {detector.status}", "ok" if detector.ready else "warn")

bar_col, clock_col = st.columns([4.15, 1.45], vertical_alignment="center", gap="small")
with bar_col:
    topbar([
        ("hosted runtime" if cloud else "local runtime", "warn" if cloud else "info"),
        model_chip,
        ("sensor connected" if link.connected else "sensor idle", "ok" if link.connected else ""),
        ("zone valid" if not zone_error else "zone invalid", "ok" if not zone_error else "bad"),
    ])
with clock_col:
    mission_clock()

if page == "Mission monitor":
    source_signature = (
        mode, scenario_name, int(cam_index),
        getattr(upload, "name", None), getattr(upload, "size", None),
    )
    render_monitor(
        zone=zone, zone_error=zone_error, confidence=confidence, sound_on=sound_on,
        mode=mode, scenario_name=scenario_name, upload=upload, cam_index=cam_index,
        source_signature=source_signature,
    )
elif page == "Events & analytics":
    render_history()
else:
    render_about()
