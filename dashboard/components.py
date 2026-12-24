"""Reusable dashboard pieces: mission bar, telemetry, risk card, 3D zone twin, lists and charts."""

from __future__ import annotations

import html
import math
import time
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config.settings import PROJECT_ID

STATE_COLOURS = {"SAFE": "#3fdba0", "CAUTION": "#ffb64d", "HIGH RISK": "#ff5470"}
TONES = {"SAFE": "safe", "CAUTION": "caution", "HIGH RISK": "high"}

IST_TZ = "Asia/Kolkata"
try:  # zoneinfo depends on system tz data; degrade to UTC instead of crashing.
    ZoneInfo(IST_TZ)
    _HAS_IST = True
except Exception:  # pragma: no cover - environment dependent
    _HAS_IST = False

# --- 3D zone twin geometry ------------------------------------------------------
ROAD_WIDTH_M = 10.0      # lateral extent of the schematic road
ROAD_DEPTH_M = 8.0       # extent from the camera towards the horizon
RAIL_IMAGE_Y = 0.40      # image-space y of the rail line (matches the default zone top)
GAUGE_M = 1.435          # standard track gauge, used only for schematic realism
WALL_HEIGHT_M = 1.15
OBJECT_HEIGHT_M = {
    "person": 1.7, "bicycle": 1.5, "motorcycle": 1.5,
    "car": 1.5, "bus": 3.0, "truck": 2.6, "train": 3.5,
}
OBJECT_SYMBOL = {
    "person": "circle", "bicycle": "diamond", "motorcycle": "diamond",
    "car": "square", "bus": "square", "truck": "square", "train": "cross",
}
C_IN_ZONE = "#ff5470"
C_APPROACHING = "#ffb64d"
C_CLEAR = "#43d7ee"
C_RAIL = "#93a7bd"
C_SLEEPER = "#5a4a3d"

# Twin v2 extras: per-class vehicle footprints (length, width, height in metres).
VEHICLE_DIMS = {
    "car": (4.4, 1.8, 1.45), "bus": (9.0, 2.5, 2.9), "truck": (8.2, 2.5, 2.9),
    "train": (12.0, 2.6, 3.2),
}
PERSON_BODY = (0.46, 0.44, 1.05)   # torso box for pedestrians
RIDER_BODY = (1.9, 0.6, 1.0)       # bicycle / motorcycle body box
ARM_RAISED_DEG = 60.0              # boom arm angle when traffic may pass
ARM_CLOSED_DEG = 6.0               # boom arm angle while the crossing is protected
BARRIER_Z_OFFSET = 1.75            # boom line distance (m) from the rail centre
TRAIN_LOOP_SECONDS = 9.0           # schematic pass-through duration per approach
VIEW_PRESETS = ("Orbit", "Trackside", "Top-down", "Driver POV")
# Plotly scene-camera presets (normalized box units, y-up).
_VIEW_CAMERA = {
    "Orbit": dict(eye=dict(x=0.95, y=1.05, z=-1.35), center=dict(x=0, y=-0.3, z=0.42),
                  up=dict(x=0, y=1, z=0)),
    "Trackside": dict(eye=dict(x=1.18, y=0.24, z=0.6), center=dict(x=0, y=-0.12, z=0.38),
                      up=dict(x=0, y=1, z=0)),
    "Top-down": dict(eye=dict(x=0.001, y=1.55, z=0.35), center=dict(x=0, y=0.0, z=0.35),
                     up=dict(x=0, y=0.001, z=1)),
    "Driver POV": dict(eye=dict(x=0.0, y=0.17, z=-0.3), center=dict(x=0, y=0.0, z=0.85),
                       up=dict(x=0, y=1, z=0)),
}


def _chip(label: str, tone: str = "") -> str:
    return f'<span class="chip {tone}"><i></i>{html.escape(str(label))}</span>'


def topbar(chips=()) -> None:
    chip_html = "".join(_chip(label, tone) for label, tone in chips)
    st.markdown(
        '<div class="missionbar"><div class="mb-left"><div class="mb-emblem">LC</div>'
        '<div><div class="mb-title">Intelligent Unmanned <em>Level-Crossing</em> Risk Monitor</div>'
        f'<div class="mb-meta">{PROJECT_ID} · camera-based risk awareness · demo prototype</div>'
        f"</div></div>"
        f'<div class="mb-right">{chip_html}</div></div>',
        unsafe_allow_html=True,
    )


def _clock_tick() -> None:
    utc = datetime.now(UTC)
    zones = [("UTC", utc)]
    if _HAS_IST:
        zones.insert(0, ("IST", utc.astimezone(ZoneInfo(IST_TZ))))
    spans, dates = [], set()
    for name, value in zones:
        spans.append(f'<span class="t">{value.strftime("%H:%M:%S")}</span>'
                     f'<span class="tz">{name}</span>')
        dates.add(value.strftime("%d %b %Y"))
    date = dates.pop() if len(dates) == 1 else " · ".join(sorted(dates))
    sep = '<span class="sep"></span>' if len(spans) > 1 else ""
    st.markdown(
        f'<div class="clock">{sep.join(spans)}<span class="sep"></span>'
        f'<span class="tz">{html.escape(date)}</span></div>',
        unsafe_allow_html=True,
    )


@st.fragment(run_every=1.0)
def mission_clock() -> None:
    """Live IST/UTC instrument clock. A tiny fragment so the page itself is untouched."""
    _clock_tick()


def page_intro(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-intro"><div class="bar"></div><div>'
        f"<h1>{html.escape(title)}</h1>"
        f"<p>{html.escape(subtitle)}</p></div></div>",
        unsafe_allow_html=True,
    )


def telemetry(items) -> None:
    """items: sequence of (label, value_markup, tone)."""
    cells = "".join(
        f'<div class="cell"><div class="k">{html.escape(str(label))}</div>'
        f'<div class="v">{_chip(value, tone) if tone is not None else html.escape(str(value))}</div></div>'
        for label, value, tone in items
    )
    st.markdown(f'<div class="telemetry">{cells}</div>', unsafe_allow_html=True)


def risk_panel(assessment) -> None:
    tone = TONES.get(assessment.state, "safe")
    factors = "".join(f"<li>{html.escape(str(factor))}</li>" for factor in assessment.factors)
    stamp = assessment.timestamp.strftime("%H:%M:%S")
    score = max(0, min(100, int(assessment.score)))
    st.markdown(
        f'<section class="risk-panel {tone}" style="--tone:var(--{tone});--pct:{score}">'
        '<div class="risk-head">'
        f'<div class="gauge"><b>{score}<small>/100</small></b></div>'
        f'<div><div class="risk-state">{assessment.state}</div>'
        f'<div class="risk-time">updated {stamp}</div></div>'
        "</div>"
        '<div class="risk-scale"><div class="marker"></div></div>'
        '<div class="risk-scale-labels"><span>safe · 0</span>'
        "<span>caution · 25</span><span>high · 75</span></div>"
        f'<ul class="risk-factors">{factors}</ul></section>',
        unsafe_allow_html=True,
    )


def kpi_grid(items, columns: int = 2) -> None:
    """items: sequence of (label, value, note)."""
    cells = "".join(
        f'<div class="kpi"><span>{html.escape(str(label))}</span>'
        f"<strong>{html.escape(str(value))}</strong>"
        f"<em>{html.escape(str(note))}</em></div>"
        for label, value, note in items
    )
    style = f' style="grid-template-columns:repeat({int(columns)},minmax(0,1fr))"'
    st.markdown(f'<div class="kpis"{style}>{cells}</div>', unsafe_allow_html=True)


def objects_list(objects) -> None:
    if not objects:
        st.markdown(
            '<div class="empty-note">No supported road user in view.<br>'
            "Looking for person, bicycle, car, motorcycle, bus, truck.</div>",
            unsafe_allow_html=True,
        )
        return
    rows = [
        '<div class="obj-row head"><span>ID</span><span>Class</span>'
        "<span>Conf</span><span>Zone</span><span>Dwell</span><span>ETA</span></div>"
    ]
    for obj in objects:
        inside = bool(obj["in_zone"])
        dwell = f"{obj['dwell']:.1f}s" if inside else "—"
        eta = obj.get("eta")
        eta_text = (f"~{eta:.1f}s" if (obj.get("approaching") and not inside
                                       and eta is not None) else "—")
        rows.append(
            f'<div class="obj-row {"inside" if inside else ""}">'
            f'<span class="obj-id">#{obj["track_id"]}</span>'
            f'<span>{html.escape(str(obj["label"]).title())}</span>'
            f'<span>{float(obj["confidence"]):.0%}</span>'
            f'<span class="tag {"in" if inside else "out"}">{"in" if inside else "out"}</span>'
            f"<span>{dwell}</span>"
            f'<span class="obj-eta">{eta_text}</span></div>'
        )
    st.markdown(f'<div class="obj-list">{"".join(rows)}</div>', unsafe_allow_html=True)


def provenance(lines, label: str = "Provenance") -> None:
    body = "<br>".join(line.replace("<b>", "<span>").replace("</b>", "</span>") for line in lines)
    st.markdown(
        f'<div class="provenance"><b>{html.escape(label)}</b>{body}</div>',
        unsafe_allow_html=True,
    )


def empty_stage(title: str, message: str) -> None:
    st.markdown(
        f'<div class="empty-stage"><strong>{html.escape(title)}</strong>'
        f"<span>{html.escape(message)}</span></div>",
        unsafe_allow_html=True,
    )


def stage_block(payload_b64: str, *, running: bool, source: str, fps: float,
                confidence: float, zone_points: int, model: str) -> None:
    """Video frame plus corner HUD overlays, emitted as one HTML block."""
    state_chip = ('<span class="hud-pill red"><span class="rec-dot"></span>&nbsp;LIVE</span>'
                  if running else
                  '<span class="hud-pill"><span class="rec-dot idle"></span>&nbsp;STANDBY</span>')
    stamp = datetime.now(UTC).astimezone().strftime("%d %b %Y · %H:%M:%S")
    st.markdown(
        '<div class="stage-wrap">'
        '<img class="stage-frame" alt="Annotated level-crossing frame" '
        f'src="data:image/jpeg;base64,{payload_b64}">'
        f'<div class="hud tl">{state_chip}<span class="hud-pill">{html.escape(source)}</span></div>'
        f'<div class="hud tr">'
        f'<span class="hud-pill">{fps:.1f} FPS</span>'
        f'<span class="hud-pill">CONF {confidence:.2f}</span></div>'
        f'<div class="hud bl"><span class="hud-pill">{stamp}</span></div>'
        f'<div class="hud br"><span class="hud-pill">ZONE {int(zone_points)}PT</span>'
        f'<span class="hud-pill">{html.escape(model)}</span></div>'
        "</div>",
        unsafe_allow_html=True,
    )


def history_table(rows) -> None:
    if not rows:
        st.markdown(
            '<div class="empty-stage"><strong>No events recorded yet</strong>'
            "<span>Start the demo scene or a live source to record risk states and "
            "danger-zone transitions.</span></div>",
            unsafe_allow_html=True,
        )
        return
    frame = pd.DataFrame(rows)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    frame["in_zone"] = frame["in_zone"].astype(bool)
    frame = frame.rename(columns={
        "timestamp": "Time", "event_type": "Event", "risk_level": "Risk",
        "risk_score": "Score", "source": "Source", "objects": "Objects",
        "detail": "Detail", "dwell_seconds": "Dwell (s)", "reason": "Explanation",
    })
    columns = ["Time", "Event", "Risk", "Score", "Source", "Objects", "Explanation"]
    st.dataframe(
        frame[columns], hide_index=True, width="stretch", height=430,
        column_config={
            "Time": st.column_config.TextColumn(width=140),
            "Event": st.column_config.TextColumn(width=100),
            "Risk": st.column_config.TextColumn(width=85),
            "Score": st.column_config.NumberColumn(width=55, help="0–100 attention score"),
            "Source": st.column_config.TextColumn(width=140),
            "Objects": st.column_config.TextColumn(width=90),
            "Explanation": st.column_config.TextColumn(width=280),
        },
    )


# ------------------------------------------------------------------------- 3D twin
def _lat(x_norm: float) -> float:
    """Image-space x (0..1) to lateral metres across the road."""
    return (float(x_norm) - 0.5) * ROAD_WIDTH_M


def _depth(y_norm: float) -> float:
    """Image-space y (0..1, growing downwards) to metres from the camera."""
    return (1.0 - float(y_norm)) * ROAD_DEPTH_M


# Two triangles per face; vertices ordered ring A 0-3, ring B 4-7 (matching order).
_BOX_FACES = ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 4, 1), (1, 4, 5),
              (1, 5, 2), (2, 5, 6), (2, 6, 3), (3, 6, 7), (3, 7, 0), (0, 7, 4))


def _box_vertices(cx: float, cz: float, length: float, width: float, height: float,
                  y0: float = 0.0):
    """8 vertices of an axis-aligned box centred at (cx, cz); rings at y0 and y0+height."""
    a, b = length / 2, width / 2
    return [
        (cx - a, y0, cz - b), (cx + a, y0, cz - b),
        (cx + a, y0, cz + b), (cx - a, y0, cz + b),
        (cx - a, y0 + height, cz - b), (cx + a, y0 + height, cz - b),
        (cx + a, y0 + height, cz + b), (cx - a, y0 + height, cz + b),
    ]


def _yawed_box_vertices(cx: float, cz: float, length: float, width: float, height: float,
                        gamma: float = 0.0, y0: float = 0.0):
    """Box whose footprint is rotated by ``gamma`` (radians) in the x-z plane.

    Used to align vehicle bodies with their measured direction of travel.
    """
    a, b = length / 2, width / 2
    cos_g, sin_g = math.cos(gamma), math.sin(gamma)
    verts = []
    for y in (y0, y0 + height):
        for dx, dz in ((-a, -b), (a, -b), (a, b), (-a, b)):
            verts.append((cx + dx * cos_g - dz * sin_g, y,
                          cz + dx * sin_g + dz * cos_g))
    return verts


def _arm_vertices(x0: float, y0: float, z0: float, seg_len: float, phi: float,
                  thickness: float = 0.17, depth: float = 0.24):
    """One boom-barrier segment: a box rotated by ``phi`` (radians) in the x-y plane.

    ``phi = 0`` lies along +x (road-across), larger angles lift the free end upwards,
    which is how a level-crossing boom retracts when traffic may pass.
    """
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    hx, hy = seg_len / 2, thickness / 2
    corners = ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))
    verts = []
    for dz in (-depth / 2, depth / 2):
        for dx, dy in corners:
            verts.append((x0 + dx * cos_p - dy * sin_p,
                          y0 + dx * sin_p + dy * cos_p, z0 + dz))
    return verts


def _append_box(x, y, z, i, j, k, verts) -> None:
    """Append one box (8 vertices + 12 triangles) into merged trace arrays."""
    offset = len(x)
    for vx, vy, vz in verts:
        x.append(vx)
        y.append(vy)
        z.append(vz)
    for a, b, c in _BOX_FACES:
        i.append(offset + a)
        j.append(offset + b)
        k.append(offset + c)
