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

STATE_COLOURS = {"SAFE": "#34e0a1", "CAUTION": "#ffb64d", "HIGH RISK": "#ff4d6f"}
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
C_IN_ZONE = "#ff4d6f"
C_APPROACHING = "#ffb64d"
C_CLEAR = "#3fd6ff"
C_RAIL = "#b7c6da"
C_SLEEPER = "#4a3d33"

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
    "Orbit": dict(eye=dict(x=1.05, y=1.10, z=-1.42), center=dict(x=0, y=-0.28, z=0.40),
                  up=dict(x=0, y=1, z=0)),
    "Trackside": dict(eye=dict(x=1.22, y=0.26, z=0.62), center=dict(x=0, y=-0.10, z=0.36),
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


def _static_environment(zone) -> list:
    """Merged mesh traces for the crossing infrastructure: road, track, sign, mast, towers.

    Everything here is static for a given zone polygon, so these traces are cheap to
    rebuild and the dynamic actors (barriers, signal, train, road users) sit on top.
    """
    hw, d = ROAD_WIDTH_M / 2, ROAD_DEPTH_M
    rail = _depth(RAIL_IMAGE_Y)
    groups = {name: ([], [], [], [], [], []) for name in
              ("terrain", "asphalt", "deck", "metal", "wood", "white")}
    add = groups

    # Terrain slab and track ballast shoulder.
    _append_box(*add["terrain"], _box_vertices(0, d / 2 - 0.2, 2 * hw + 5.6, d + 4.4,
                                               0.04, y0=-0.041))
    _append_box(*add["terrain"], _box_vertices(0, rail, 2 * hw + 3.0, 3.0, 0.14))
    # Road surface (continuous past the crossing) and the slightly raised deck.
    _append_box(*add["asphalt"], _box_vertices(0, d * 0.52, 2 * hw, d * 1.02, 0.05, y0=0.001))
    _append_box(*add["deck"], _box_vertices(0, rail, 2 * hw, 2.7, 0.062, y0=0.002))
    # Sleepers under the rails.
    for index in range(-12, 13):
        sleeper_x = index * 0.62
        if abs(sleeper_x) <= hw + 0.9:
            _append_box(*add["wood"], _box_vertices(sleeper_x, rail, 0.2, 2.5, 0.1, y0=0.14))
    # Two rails.
    for side in (1, -1):
        _append_box(*add["metal"], _box_vertices(0, rail + side * GAUGE_M / 2,
                                                 2 * hw + 1.8, 0.09, 0.12, y0=0.24))
    # Road centre dashes on both approaches, then stop lines either side of the deck.
    for z_start, z_end in ((0.8, rail - 2.1), (rail + 2.1, d - 0.5)):
        z = z_start
        while z < z_end:
            _append_box(*add["white"], _box_vertices(0, z, 0.14, 0.8, 0.014, y0=0.051))
            z += 1.35
    for z_line in (rail - 1.9, rail + 1.9):
        _append_box(*add["white"], _box_vertices(0, z_line, 2 * hw - 0.5, 0.24, 0.014, y0=0.051))
    # Crossbuck sign (left shoulder): post plus two crossed plates.
    _append_box(*add["metal"], _box_vertices(-(hw + 0.6), rail + 1.5, 0.12, 0.12, 2.4))
    for angle in (0.72, -0.72):
        _append_box(*add["white"], _arm_vertices(-(hw + 0.6), 2.6, rail + 1.5, 1.15, angle,
                                                 thickness=0.26, depth=0.05))
    # Signal mast (right shoulder): post and dark lamp housing; lamps are a dynamic trace.
    _append_box(*add["metal"], _box_vertices(hw + 0.75, rail + 1.5, 0.16, 0.16, 2.75))
    _append_box(*add["terrain"], _box_vertices(hw + 0.75, rail + 1.5, 0.42, 0.36, 0.95, y0=1.98))
    # Camera tower CAM 01 (right shoulder, near the viewer) with its head unit.
    _append_box(*add["metal"], _box_vertices(hw + 1.0, 0.55, 0.18, 0.18, 3.3))
    _append_box(*add["terrain"], _box_vertices(hw + 1.0, 0.55, 0.55, 0.4, 0.42, y0=3.05))
    # Boom-barrier posts at both road edges, just before the deck.
    for post_x in (-(hw - 0.3), hw - 0.3):
        _append_box(*add["metal"], _box_vertices(post_x, rail - BARRIER_Z_OFFSET,
                                                 0.3, 0.3, 1.0))
        _append_box(*add["terrain"], _box_vertices(post_x, rail - BARRIER_Z_OFFSET,
                                                   0.34, 0.5, 0.22, y0=1.0))

    traces = []
    palette = {"terrain": "#060b14", "asphalt": "#1b2536", "deck": "#2a3a52",
               "metal": "#c3d2e4", "wood": "#54432f", "white": "#f2f7fd"}
    for name, (x, y, z, i, j, k) in groups.items():
        if not i:
            continue
        traces.append(go.Mesh3d(
            x=x, y=y, z=z, i=i, j=j, k=k, color=palette[name], flatshading=True,
            hoverinfo="skip", showlegend=False, name=name,
            lighting=dict(ambient=0.42, diffuse=0.95, specular=0.28, fresnel=0.12,
                          roughness=0.72),
        ))

    # Runway-style edge lights marking the monitored corridor.
    edge_x, edge_y, edge_z, edge_c = [], [], [], []
    for z_mark in [rail - 1.6, rail + 1.6, rail + 3.4, rail + 5.0]:
        for side in (-1, 1):
            edge_x.append(side * (hw - 0.15))
            edge_y.append(0.09)
            edge_z.append(z_mark)
            edge_c.append("#3fd6ff")
    traces.append(go.Scatter3d(
        x=edge_x, y=edge_y, z=edge_z, mode="markers",
        marker=dict(size=3.5, color=edge_c, symbol="circle", line=dict(width=0)),
        hoverinfo="skip", showlegend=False, name="corridor lights",
    ))

    # Camera field-of-view wedge over the monitored road area.
    apex = (hw + 1.0, 3.1, 0.55)
    base = [(1.2, 0.06, rail - 1.4), (hw - 0.5, 0.06, rail - 1.4),
            (hw - 0.5, 0.06, 1.8), (1.2, 0.06, 1.8)]
    traces.append(go.Mesh3d(
        x=[apex[0]] + [p[0] for p in base], y=[apex[1]] + [p[1] for p in base],
        z=[apex[2]] + [p[2] for p in base],
        i=[0, 0, 0, 0], j=[1, 2, 3, 4], k=[2, 3, 4, 1],
        color=C_CLEAR, opacity=0.06, hoverinfo="skip", showlegend=False, name="camera fov",
    ))
    traces.append(go.Scatter3d(
        x=[hw + 1.0], y=[3.75], z=[0.55], mode="markers+text",
        marker=dict(size=6, color=C_CLEAR, symbol="square"),
        text=["CAM 01"], textposition="top center",
        textfont=dict(size=9, color=C_CLEAR, family="JetBrains Mono"),
        hoverinfo="skip", showlegend=False,
    ))
    return traces


def _zone_traces(zone, objects):
    """Danger-zone floor, walls, edge ropes and corner pillars, colour-coded by occupancy."""
    traces = []
    if len(zone) < 3:
        return traces
    colour = C_IN_ZONE if any(bool(o.get("in_zone")) for o in objects) else C_CLEAR
    pts = [(_lat(x), WALL_HEIGHT_M * 0.012, _depth(y)) for x, y in zone]
    xs, ys, zs = zip(*pts, strict=True)
    n = len(pts)
    traces.append(go.Mesh3d(
        x=xs, y=ys, z=zs, i=[0] * (n - 2), j=list(range(1, n - 1)),
        k=list(range(2, n)), color=colour, opacity=0.26, hoverinfo="skip",
        showlegend=False, name="danger zone",
    ))
    closed = list(pts) + [pts[0]]
    bx, by, bz = zip(*closed, strict=True)
    traces.append(go.Scatter3d(
        x=bx, y=[WALL_HEIGHT_M] * len(bx), z=bz, mode="lines",
        line=dict(color=colour, width=4), hoverinfo="skip", showlegend=False,
        name="zone wall top",
    ))
    traces.append(go.Scatter3d(
        x=bx, y=[0.012] * len(bx), z=bz, mode="lines",
        line=dict(color=colour, width=4), hoverinfo="skip", showlegend=False,
        name="zone edge",
    ))
    vx, vy, vz = [], [], []
    for point_x, _, point_z in pts:
        vx += [point_x, point_x, None]
        vy += [0.012, WALL_HEIGHT_M, None]
        vz += [point_z, point_z, None]
    traces.append(go.Scatter3d(
        x=vx, y=vy, z=vz, mode="lines", line=dict(color=colour, width=2),
        hoverinfo="skip", showlegend=False,
    ))
    wx, wy, wz, wi, wj, wk = [], [], [], [], [], []
    for index in range(n):
        ax, _, az = pts[index]
        bxp, _, bzp = pts[(index + 1) % n]
        offset = len(wx)
        for corner in ((ax, 0.012, az), (bxp, 0.012, bzp),
                       (bxp, WALL_HEIGHT_M, bzp), (ax, WALL_HEIGHT_M, az)):
            wx.append(corner[0])
            wy.append(corner[1])
            wz.append(corner[2])
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            wi.append(offset + a)
            wj.append(offset + b)
            wk.append(offset + c)
    traces.append(go.Mesh3d(
        x=wx, y=wy, z=wz, i=wi, j=wj, k=wk, color=colour, opacity=0.10,
        hoverinfo="skip", showlegend=False, name="zone walls",
    ))
    # Lit corner pillars: read as "the zone is armed" from any viewing angle.
    px, py, pz, pi, pj, pk = [], [], [], [], [], []
    for point_x, _, point_z in pts:
        _append_box(px, py, pz, pi, pj, pk,
                    _box_vertices(point_x, point_z, 0.18, 0.18, 0.55, y0=0.012))
    traces.append(go.Mesh3d(
        x=px, y=py, z=pz, i=pi, j=pj, k=pk, color=colour, opacity=0.85,
        flatshading=True, hoverinfo="skip", showlegend=False, name="zone pillars",
    ))
    return traces


def _barrier_traces(angle_deg: float) -> list:
    """Two striped boom arms pivoting at the road edges; angle follows the risk state."""
    hw = ROAD_WIDTH_M / 2
    rail = _depth(RAIL_IMAGE_Y)
    z_line = rail - BARRIER_Z_OFFSET
    theta = math.radians(max(0.0, min(90.0, angle_deg)))
    seg_len, seg_count = 1.3, 4
    groups = {"red": ([], [], [], [], [], []), "white": ([], [], [], [], [], [])}
    for pivot_x, phi in ((-(hw - 0.48), theta), (hw - 0.48, math.pi - theta)):
        for index in range(seg_count):
            distance = (index + 0.55) * seg_len
            x0 = pivot_x + distance * math.cos(phi)
            y0 = 0.98 + distance * math.sin(phi)
            colour = "red" if index % 2 == 0 else "white"
            _append_box(*groups[colour],
                        _arm_vertices(x0, y0, z_line, seg_len, phi,
                                      thickness=0.17, depth=0.24))
    traces = []
    for colour, arrays in groups.items():
        x, y, z, i, j, k = arrays
        if not i:
            continue
        traces.append(go.Mesh3d(
            x=x, y=y, z=z, i=i, j=j, k=k,
            color="#ff4d5f" if colour == "red" else "#f2f7fd",
            flatshading=True, hoverinfo="skip", showlegend=False, name=f"boom {colour}",
            lighting=dict(ambient=0.45, diffuse=0.9, specular=0.3, fresnel=0.12,
                          roughness=0.55),
        ))
    return traces


def _signal_traces(state: str) -> list:
    """Signal head lamps: exactly one lamp is lit for the live risk state."""
    hw = ROAD_WIDTH_M / 2
    rail = _depth(RAIL_IMAGE_Y)
    # Lamps sit just in front of the housing face, towards the road, so they stay
    # visible from every viewing angle.
    lamp_x, lamp_z = hw + 0.75 - 0.31, rail + 1.5
    lamps = (("HIGH RISK", C_IN_ZONE, 2.62), ("CAUTION", C_APPROACHING, 2.42),
             ("SAFE", "#3fdba0", 2.22))
    xs, ys, zs, colours, sizes = [], [], [], [], []
    for name, colour, y in lamps:
        xs.append(lamp_x)
        ys.append(y)
        zs.append(lamp_z)
        if state == name:
            colours.append(colour)
            sizes.append(12)
        else:
            colours.append("#2e3a4d")
            sizes.append(6)
    traces = [go.Scatter3d(
        x=xs, y=ys, z=zs, mode="markers",
        marker=dict(size=sizes, color=colours, symbol="circle",
                    line=dict(width=1, color="rgba(255,255,255,0.35)")),
        hoverinfo="text", text=[f"signal · {state}" for _ in xs], showlegend=False,
    )]
    return traces


def _train_traces(progress: float) -> list:
    """Schematic inbound train: a steel EMU with a saffron stripe hauling three wagons.

    The feed carries on/off only, so the motion is a timed loop — never a measured
    train distance. It exists to make the approach input impossible to miss in 3D.
    """
    hw = ROAD_WIDTH_M / 2
    rail = _depth(RAIL_IMAGE_Y)
    span = 2 * hw + 22
    head_x = -hw - 11 + max(0.0, min(1.0, progress)) * span
    steel = ([], [], [], [], [], [])
    saffron = ([], [], [], [], [], [])
    dark = ([], [], [], [], [], [])
    _append_box(*steel, _box_vertices(head_x, rail, 3.4, 2.4, 2.2, y0=0.5))
    _append_box(*saffron, _box_vertices(head_x, rail, 3.42, 2.42, 0.5, y0=1.35))
    _append_box(*dark, _box_vertices(head_x + 1.9, rail, 0.7, 2.2, 1.3, y0=0.4))
    _append_box(*dark, _box_vertices(head_x - 1.0, rail, 1.1, 2.3, 0.8, y0=2.7))
    for index in range(3):
        wagon_x = head_x - 3.7 - index * 3.5
        _append_box(*steel, _box_vertices(wagon_x, rail, 3.1, 2.3, 1.9, y0=0.55))
        _append_box(*saffron, _box_vertices(wagon_x, rail, 3.12, 2.32, 0.4, y0=1.42))
        _append_box(*dark, _box_vertices(wagon_x, rail, 2.6, 2.1, 0.5, y0=2.45))
    for unit_x in (head_x, head_x - 3.7, head_x - 7.2, head_x - 10.7):
        for wheel_x in (unit_x - 1.0, unit_x + 1.0):
            _append_box(*dark, _box_vertices(wheel_x, rail, 0.6, 2.1, 0.35, y0=0.12))
    traces = []
    for name, arrays, colour in (("body", steel, "#aebfce"),
                                 ("stripe", saffron, "#ff9e3d"),
                                 ("gear", dark, "#141c29")):
        x, y, z, i, j, k = arrays
        if not i:
            continue
        traces.append(go.Mesh3d(
            x=x, y=y, z=z, i=i, j=j, k=k, color=colour,
            flatshading=True, hoverinfo="skip", showlegend=False, name=f"train {name}",
            lighting=dict(ambient=0.38, diffuse=0.95, specular=0.35, fresnel=0.15,
                          roughness=0.45),
        ))
    traces.append(go.Scatter3d(
        x=[head_x], y=[3.4], z=[rail], mode="text",
        text=["INBOUND TRAIN · schematic"], textposition="top center",
        textfont=dict(size=9, color=C_IN_ZONE, family="JetBrains Mono"),
        hoverinfo="skip", showlegend=False,
    ))
    return traces


def _vehicle_traces(objects):
    """Road users as solid 3D models: class-shaped bodies, trails, ETA rays, hover data."""
    bodies = {colour: ([], [], [], [], [], [])
              for colour in (C_IN_ZONE, C_APPROACHING, C_CLEAR)}
    glass = ([], [], [], [], [], [])
    heads = []
    trail_x, trail_y, trail_z, trail_c, trail_meta = [], [], [], [], []
    ray_x, ray_y, ray_z, ray_c, ray_text = [], [], [], [], []

    for obj in objects:
        ground = obj.get("ground")
        if not ground:
            continue
        gx, gy = float(ground[0]), float(ground[1])
        x, z = _lat(gx), _depth(gy)
        label = str(obj.get("label", "object"))
        colour = (C_IN_ZONE if obj.get("in_zone")
                  else C_APPROACHING if obj.get("approaching") else C_CLEAR)
        eta = obj.get("eta")
        dwell = float(obj.get("dwell") or 0.0)
        text = f"#{obj.get('track_id', '?')} {label}"
        if obj.get("in_zone") and dwell:
            text += f" · {dwell:.1f}s in zone"
        if obj.get("approaching") and not obj.get("in_zone") and eta is not None:
            text += f" · ETA {eta:.1f}s"

        # Heading from the last trail segment, so bodies face the way they move.
        trail = obj.get("trail") or []
        gamma = 0.0
        if len(trail) >= 2:
            (p1x, p1y), (p2x, p2y) = trail[-2], trail[-1]
            dx, dz = _lat(p2x) - _lat(p1x), _depth(p2y) - _depth(p1y)
            if math.hypot(dx, dz) > 0.25:
                gamma = math.atan2(dz, dx)

        if label in VEHICLE_DIMS:
            length, width, height = VEHICLE_DIMS[label]
            _append_box(*bodies[colour],
                        _yawed_box_vertices(x, z, length, width, height, gamma, y0=0.08))
            _append_box(*glass,
                        _yawed_box_vertices(x, z, length * 0.45, width * 0.88, 0.55,
                                            gamma, y0=0.08 + height * 0.52))
            head_y = height + 0.35
        elif label == "person":
            _append_box(*bodies[colour],
                        _yawed_box_vertices(x, z, *PERSON_BODY, gamma, y0=0.28))
            head_y = PERSON_BODY[2] + 0.62
        else:  # bicycle, motorcycle and anything unrecognised: rider-scale model
            _append_box(*bodies[colour],
                        _yawed_box_vertices(x, z, *RIDER_BODY, gamma, y0=0.22))
            head_y = RIDER_BODY[2] + 0.55
        heads.append({"x": x, "y": head_y, "z": z, "text": text, "colour": colour,
                      "symbol": OBJECT_SYMBOL.get(label, "circle")})

        if len(trail) >= 2:
            for past_x, past_y in trail:
                trail_x.append(_lat(past_x))
                trail_y.append(0.045)
                trail_z.append(_depth(past_y))
                trail_c.append(colour)
                trail_meta.append(f"#{obj.get('track_id', '?')} {label}")
            trail_x.append(None)
            trail_y.append(None)
            trail_z.append(None)
            trail_c.append(colour)
            trail_meta.append("")

        entry = obj.get("entry_norm")
        if obj.get("approaching") and entry and not obj.get("in_zone"):
            ex, ez = _lat(float(entry[0])), _depth(float(entry[1]))
            ray_x += [x, ex, None]
            ray_y += [0.08, 0.08, None]
            ray_z += [z, ez, None]
            ray_c += [C_APPROACHING, C_APPROACHING, C_APPROACHING]
            ray_text += ["", f"ETA {eta:.1f}s" if eta is not None else "closing in", ""]

    traces = []
    for colour, arrays in bodies.items():
        x, y, z, i, j, k = arrays
        if not i:
            continue
        traces.append(go.Mesh3d(
            x=x, y=y, z=z, i=i, j=j, k=k, color=colour, flatshading=True,
            hoverinfo="skip", showlegend=False, name=f"users {colour}",
            lighting=dict(ambient=0.45, diffuse=0.9, specular=0.3, fresnel=0.12,
                          roughness=0.5),
        ))
    gx, gy, gz, gi, gj, gk = glass
    if gi:
        traces.append(go.Mesh3d(
            x=gx, y=gy, z=gz, i=gi, j=gj, k=gk, color="#131d2c", flatshading=True,
            hoverinfo="skip", showlegend=False, name="glass",
        ))
    if trail_x:
        traces.append(go.Scatter3d(
            x=trail_x, y=trail_y, z=trail_z, mode="lines",
            line=dict(color=trail_c, width=3),
            customdata=trail_meta, hovertemplate="%{customdata} recent path<extra></extra>",
            showlegend=False,
        ))
    if ray_x:
        traces.append(go.Scatter3d(
            x=ray_x, y=ray_y, z=ray_z, mode="lines+text",
            line=dict(color=ray_c, width=3, dash="dash"),
            text=ray_text, textposition="middle center",
            textfont=dict(color=C_APPROACHING, size=10, family="JetBrains Mono"),
            hoverinfo="skip", showlegend=False,
        ))
    if heads:
        traces.append(go.Scatter3d(
            x=[h["x"] for h in heads], y=[h["y"] for h in heads], z=[h["z"] for h in heads],
            mode="markers+text",
            marker=dict(size=9, color=[h["colour"] for h in heads],
                        symbol=[h["symbol"] for h in heads],
                        line=dict(width=1, color="rgba(255,255,255,0.5)")),
            text=[h["text"] for h in heads], textposition="top center",
            textfont=dict(size=10, color="#d7e5f4", family="JetBrains Mono"),
            showlegend=False,
        ))
    return traces


def zone_scene_figure(zone, objects=(), approach: bool = False, state: str = "SAFE",
                      view: str = "Orbit", barrier_angle: float | None = None,
                      train_progress: float | None = None) -> go.Figure:
    """Interactive 3D digital twin of the crossing, v3.

    Infrastructure models (track, crossbuck, signal mast, camera tower, boom barriers),
    a schematic inbound train when the approach feed is active, and every tracked road
    user rendered as a class-shaped 3D body with motion trail and ETA ray. Orbit with
    the mouse; the camera stays put across data refreshes (``uirevision``).
    """
    fig = go.Figure()
    for trace in _static_environment(zone):
        fig.add_trace(trace)
    for trace in _zone_traces(zone, objects):
        fig.add_trace(trace)

    if barrier_angle is None:
        occupied = any(bool(o.get("in_zone")) for o in objects)
        barrier_angle = (ARM_CLOSED_DEG if (approach or state == "HIGH RISK" or occupied)
                         else ARM_RAISED_DEG)
    for trace in _barrier_traces(barrier_angle):
        fig.add_trace(trace)
    for trace in _signal_traces(state):
        fig.add_trace(trace)

    if approach or state == "HIGH RISK":
        if train_progress is None:
            train_progress = (time.monotonic() % TRAIN_LOOP_SECONDS) / TRAIN_LOOP_SECONDS
        for trace in _train_traces(train_progress):
            fig.add_trace(trace)

    for trace in _vehicle_traces(objects):
        fig.add_trace(trace)

    hw, d = ROAD_WIDTH_M / 2, ROAD_DEPTH_M
    camera = _VIEW_CAMERA.get(view, _VIEW_CAMERA["Orbit"])
    fig.update_layout(
        height=500, margin=dict(l=0, r=0, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        # uirevision keeps the operator's orbit/zoom across data refreshes — without it
        # every update reset the camera, which read as the scene "blinking".
        uirevision=f"twin-lock-{view}",
        font=dict(color="#93a5bc", size=10, family="Inter, sans-serif"),
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(visible=False, range=[-hw - 1.6, hw + 1.8]),
            yaxis=dict(visible=False, range=[0, 6.2]),
            zaxis=dict(visible=False, range=[-1.8, d + 1.8]),
            aspectmode="data",
            camera=camera,
        ),
    )
    return fig


def zone_3d_scene(zone, objects, approach: bool, state: str = "SAFE") -> None:
    """Render the twin, rebuilding the figure only when something visibly changed."""
    st.radio("View preset", VIEW_PRESETS, horizontal=True, key="twin_view",
             label_visibility="collapsed",
             help="Camera presets: free orbit, trackside, map view and the driver's seat.")
    view = st.session_state.get("twin_view", "Orbit")
    if view not in VIEW_PRESETS:
        view = "Orbit"

    # Boom barriers animate towards their target angle every redraw (roughly 45%/tick).
    occupied = any(bool(o.get("in_zone")) for o in objects)
    target = ARM_CLOSED_DEG if (approach or state == "HIGH RISK" or occupied) else ARM_RAISED_DEG
    current = float(st.session_state.get("barrier_angle", target))
    barrier_angle = round(current + (target - current) * 0.45, 2)
    st.session_state["barrier_angle"] = barrier_angle

    show_train = bool(approach) or state == "HIGH RISK"
    train_progress = round((time.monotonic() % TRAIN_LOOP_SECONDS) / TRAIN_LOOP_SECONDS, 3)
    sig = (
        tuple((round(float(x), 3), round(float(y), 3)) for x, y in zone),
        bool(approach),
        state,
        view,
        barrier_angle,
        train_progress if show_train else None,
        tuple(
            (obj.get("track_id"), obj.get("label"), bool(obj.get("in_zone")),
             bool(obj.get("approaching")),
             round(float(obj["ground"][0]), 3), round(float(obj["ground"][1]), 3))
            for obj in objects if obj.get("ground")
        ),
    )
    stored_sig = st.session_state.get("scene_sig")
    if sig != stored_sig or "scene_fig" not in st.session_state:
        st.session_state["scene_sig"] = sig
        st.session_state["scene_fig"] = zone_scene_figure(
            zone, objects, approach, state=state, view=view,
            barrier_angle=barrier_angle,
            train_progress=train_progress if show_train else None,
        )
    st.plotly_chart(
        st.session_state["scene_fig"], config={"displayModeBar": False},
        key="zone_scene_chart",
    )
    st.markdown(
        '<div class="twin-legend">'
        '<span class="tl-item"><i style="background:#ff4d6f"></i>inside zone</span>'
        '<span class="tl-item"><i style="background:#ffb64d"></i>closing in</span>'
        '<span class="tl-item"><i style="background:#3fd6ff"></i>clear</span>'
        '<span class="tl-item"><i style="background:#a7b8cf"></i>barriers &amp; signal '
        'follow the live risk state</span>'
        '<span class="tl-item"><i style="background:#ff9e3d"></i>schematic train = '
        'approach feed active</span>'
        '</div>',
        unsafe_allow_html=True,
    )


def session_trend(history) -> None:
    """Session risk-score sparkline with the caution and high-risk thresholds."""
    if not history:
        st.markdown('<div class="empty-note">The risk trace starts when a source runs.</div>',
                    unsafe_allow_html=True)
        return
    times = [t.strftime("%H:%M:%S") for t, _, _ in history]
    scores = [score for _, score, _ in history]
    figure = go.Figure()
    figure.add_trace(go.Scatter(
        x=list(range(len(scores))), y=scores, mode="lines", fill="tozeroy",
        line=dict(color="#3fd6ff", width=2), fillcolor="rgba(63,214,255,0.08)",
        text=times, hovertemplate="%{text}<br>score %{y}<extra></extra>",
        showlegend=False,
    ))
    figure.add_hline(y=25, line_color="#ffb64d", line_width=1, line_dash="dot",
                     annotation_text="CAUTION 25", annotation_font_size=9,
                     annotation_font_color="#ffb64d")
    figure.add_hline(y=75, line_color="#ff4d6f", line_width=1, line_dash="dot",
                     annotation_text="HIGH 75", annotation_font_size=9,
                     annotation_font_color="#ff4d6f")
    figure.update_layout(
        height=240, margin=dict(l=8, r=8, t=8, b=22),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(12,19,31,0.6)",
        font=dict(color="#93a5bc", size=10, family="Inter, sans-serif"),
        xaxis=dict(visible=False), yaxis=dict(range=[0, 105], gridcolor="#1d2a3c"),
    )
    st.plotly_chart(figure, config={"displayModeBar": False}, key="session_trend_chart")


def pipeline_flow() -> str:
    """HTML for the processing-pipeline diagram on the dossier page."""
    nodes = [
        ("Frame in", "webcam · upload · demo scene"),
        ("YOLO11n detect", "person · bike · car · bus · truck"),
        ("IoU tracker", "stable IDs, ground-point paths"),
        ("Zone test", "polygon hit + dwell timing"),
        ("Trajectory ETA", "5 s forecast of zone entry"),
        ("Risk engine", "explained SAFE / CAUTION / HIGH"),
        ("Outputs", "HUD · alerts · SQLite · reports"),
    ]
    inner = "".join(f'<div class="node"><b>{html.escape(title)}</b>'
                    f"<i>{html.escape(sub)}</i></div>" for title, sub in nodes)
    return f'<div class="pipe">{inner}</div>'


def safety_strip(message: str) -> None:
    st.markdown(f'<div class="safety-strip">{html.escape(message)}</div>',
                unsafe_allow_html=True)


def _style(figure, height: int = 280):
    figure.update_layout(
        height=height,
        margin=dict(l=14, r=10, t=42, b=14),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(12,19,31,0.6)",
        font=dict(color="#e9f1fa", size=11, family="Inter, sans-serif"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        title_font=dict(size=12),
    )
    figure.update_xaxes(gridcolor="rgba(29,42,60,0.9)", zeroline=False,
                        title_font=dict(size=10))
    figure.update_yaxes(gridcolor="rgba(29,42,60,0.9)", zeroline=False,
                        title_font=dict(size=10))
    return figure


def analytics(rows) -> None:
    if not rows:
        st.info("Charts appear once events have been recorded.")
        return
    frame = pd.DataFrame(rows)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"])

    left, right = st.columns(2, gap="medium")
    with left:
        counts = (frame["risk_level"].value_counts()
                  .reindex(["SAFE", "CAUTION", "HIGH RISK"]).fillna(0).astype(int)
                  .reset_index())
        counts.columns = ["Risk", "Events"]
        figure = px.bar(counts, x="Risk", y="Events", color="Risk", text="Events",
                        color_discrete_map=STATE_COLOURS, title="Events by risk level")
        st.plotly_chart(_style(figure), width="stretch")
    with right:
        figure = px.area(frame.sort_values("timestamp"), x="timestamp", y="risk_score",
                         color="risk_level", color_discrete_map=STATE_COLOURS,
                         title="Risk score timeline",
                         labels={"risk_score": "Score", "timestamp": ""})
        st.plotly_chart(_style(figure), width="stretch")

    classes = (frame["objects"].str.replace(r"#\d+", "", regex=True)
               .str.split(", ").explode().str.strip().str.title())
    classes = classes[classes != "None"].value_counts().head(8).reset_index()
    classes.columns = ["Object", "Events"]
    if not classes.empty:
        figure = px.bar(classes, x="Events", y="Object", orientation="h",
                        title="Object classes in recorded events",
                        color_discrete_sequence=["#ffb35c"])
        st.plotly_chart(_style(figure, height=260), width="stretch")