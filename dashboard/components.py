"""Reusable dashboard pieces: mission bar, telemetry, risk card, 3D zone twin, lists and charts."""

from __future__ import annotations

import html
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


# Two triangles per face, twelve faces per box; vertices ordered bottom ring 0-3, top ring 4-7.
_BOX_FACES = ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 4, 1), (1, 4, 5),
              (1, 5, 2), (2, 5, 6), (2, 6, 3), (3, 6, 7), (3, 7, 0), (0, 7, 4))


def _box_vertices(cx: float, cz: float, length: float, width: float, height: float):
    """8 vertices of an axis-aligned box (base at y=0) centred at (cx, cz)."""
    a, b = length / 2, width / 2
    return [
        (cx - a, 0.0, cz - b), (cx + a, 0.0, cz - b),
        (cx + a, 0.0, cz + b), (cx - a, 0.0, cz + b),
        (cx - a, height, cz - b), (cx + a, height, cz - b),
        (cx + a, height, cz + b), (cx - a, height, cz + b),
    ]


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


def zone_scene_figure(zone, objects=(), approach: bool = False) -> go.Figure:
    """Interactive 3D schematic of the crossing: rails, danger-zone volume, road users.

    A lightweight digital twin — the zone polygon and every tracked road user's
    normalized ground point are projected onto a metre-scale plan so operators can
    orbit the scene and see occupancy and closing-in behaviour from any angle.
    """
    fig = go.Figure()

    # Ground plane (asphalt) -----------------------------------------------------
    hw, d = ROAD_WIDTH_M / 2, ROAD_DEPTH_M
    fig.add_trace(go.Mesh3d(
        x=[-hw, hw, hw, -hw], y=[0, 0, 0, 0], z=[0, 0, d, d],
        i=[0, 0], j=[1, 2], k=[2, 3], color="#14243a", opacity=0.95,
        hoverinfo="skip", showlegend=False, name="road",
    ))
    fig.add_trace(go.Mesh3d(
        x=[-hw - 0.8, hw + 0.8, hw + 0.8, -hw - 0.8],
        y=[-0.03, -0.03, -0.03, -0.03], z=[0, 0, d + 1.2, d + 1.2],
        i=[0, 0], j=[1, 2], k=[2, 3], color="#0c1524", opacity=0.95,
        hoverinfo="skip", showlegend=False, name="terrain",
    ))

    # Reference grid --------------------------------------------------------------
    grid_x, grid_z = [], []
    for step in range(1, 5):        # longitudinal lines across the road (varying x)
        x = -hw + step * (ROAD_WIDTH_M / 5)
        grid_x += [x, x, None]
        grid_z += [0, d, None]
    for step in range(1, 4):        # lateral lines across the road (varying z)
        z = step * (d / 4)
        grid_x += [-hw, hw, None]
        grid_z += [z, z, None]
    fig.add_trace(go.Scatter3d(
        x=grid_x, y=[0.005] * len(grid_x), z=grid_z, mode="lines",
        line=dict(color="#2b3f5e", width=1), hoverinfo="skip", showlegend=False,
    ))

    # Camera field-of-view wedge over the road ---------------------------------------
    fig.add_trace(go.Mesh3d(
        x=[0, -hw * 0.9, hw * 0.9], y=[0.04, 0.04, 0.04], z=[-0.7, d * 0.92, d * 0.92],
        i=[0], j=[1], k=[2], color="#43d7ee", opacity=0.07,
        hoverinfo="skip", showlegend=False, name="camera fov",
    ))

    # Track: two rails on sleepers, crossing the road ------------------------------
    rail_depth = _depth(RAIL_IMAGE_Y)
    rail_a, rail_b = rail_depth + GAUGE_M / 2, rail_depth - GAUGE_M / 2
    line_x, line_y, line_z = [], [], []
    for rail in (rail_a, rail_b):
        line_x += [-hw - 0.8, hw + 0.8, None]
        line_y += [0.14, 0.14, None]
        line_z += [rail, rail, None]
    fig.add_trace(go.Scatter3d(
        x=line_x, y=line_y, z=line_z, mode="lines",
        line=dict(color=C_RAIL, width=3), hoverinfo="skip", showlegend=False,
    ))
    sleeper_x, sleeper_y, sleeper_z = [], [], []
    for x in [i * 0.65 for i in range(-9, 10)]:
        sleeper_x += [x, x, None]
        sleeper_y += [0.03, 0.03, None]
        sleeper_z += [rail_b - 0.45, rail_a + 0.45, None]
    fig.add_trace(go.Scatter3d(
        x=sleeper_x, y=sleeper_y, z=sleeper_z, mode="lines",
        line=dict(color=C_SLEEPER, width=4), hoverinfo="skip", showlegend=False,
    ))

    # Train approach: ground beam + schematic silhouette ------------------------------
    if approach:
        fig.add_trace(go.Scatter3d(
            x=[-hw - 0.8, hw + 0.8], y=[0.5, 0.5], z=[rail_depth, rail_depth],
            mode="lines+markers+text", line=dict(color=C_IN_ZONE, width=6),
            marker=dict(size=5, color=C_IN_ZONE, symbol="diamond"),
            text=["", "TRAIN INBOUND"], textposition="top center",
            textfont=dict(color=C_IN_ZONE, size=10, family="JetBrains Mono"),
            hoverinfo="skip", showlegend=False,
        ))
        # Boxcar silhouette spanning the road. The feed carries on/off only, so the
        # position is schematic by design — never a measured train distance.
        bx, by, bz, bi, bj, bk = [], [], [], [], [], []
        nose = -hw - 0.9
        for index in range(3):
            _append_box(bx, by, bz, bi, bj, bk,
                        _box_vertices(nose + index * 3.0, rail_depth, 2.7, 2.3, 2.8))
        _append_box(bx, by, bz, bi, bj, bk,
                    _box_vertices(nose + 9.0, rail_depth, 2.2, 2.3, 3.2))
        fig.add_trace(go.Mesh3d(
            x=bx, y=by, z=bz, i=bi, j=bj, k=bk, color="#ff8a5b", opacity=0.82,
            flatshading=True, hoverinfo="skip", showlegend=False, name="train",
        ))
        fig.add_trace(go.Scatter3d(
            x=[nose + 3.5], y=[4.1], z=[rail_depth], mode="text",
            text=["APPROACH FEED ACTIVE · schematic, not a measured distance"],
            textfont=dict(color=C_IN_ZONE, size=9, family="JetBrains Mono"),
            hoverinfo="skip", showlegend=False,
        ))

    # Danger-zone volume ------------------------------------------------------------
    if len(zone) >= 3:
        pts = [(_lat(x), WALL_HEIGHT_M * 0.012, _depth(y)) for x, y in zone]
        colour = C_IN_ZONE if any(bool(o.get("in_zone")) for o in objects) else C_CLEAR
        xs, ys, zs = zip(*pts, strict=True)
        n = len(pts)
        fig.add_trace(go.Mesh3d(
            x=xs, y=ys, z=zs, i=[0] * (n - 2), j=list(range(1, n - 1)),
            k=list(range(2, n)), color=colour, opacity=0.30, hoverinfo="skip",
            showlegend=False, name="danger zone",
        ))
        closed = list(pts) + [pts[0]]
        bx, by, bz = zip(*closed, strict=True)
        fig.add_trace(go.Scatter3d(
            x=bx, y=[WALL_HEIGHT_M] * len(bx), z=bz, mode="lines",
            line=dict(color=colour, width=4), hoverinfo="skip", showlegend=False,
            name="zone wall top",
        ))
        fig.add_trace(go.Scatter3d(
            x=bx, y=[0.012] * len(bx), z=bz, mode="lines",
            line=dict(color=colour, width=4), hoverinfo="skip", showlegend=False,
            name="zone edge",
        ))
        vx, vy, vz = [], [], []
        for px, _, pz in pts:
            vx += [px, px, None]
            vy += [0.012, WALL_HEIGHT_M, None]
            vz += [pz, pz, None]
        fig.add_trace(go.Scatter3d(
            x=vx, y=vy, z=vz, mode="lines", line=dict(color=colour, width=2),
            hoverinfo="skip", showlegend=False,
        ))
        # Translucent wall panels along every zone edge.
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
        fig.add_trace(go.Mesh3d(
            x=wx, y=wy, z=wz, i=wi, j=wj, k=wk, color=colour, opacity=0.10,
            hoverinfo="skip", showlegend=False, name="zone walls",
        ))

    # Road users: stems, glowing heads, motion trails and forecast rays ---------------
    stems, heads = [], []
    trail_traces, ray_traces = [], []
    for obj in objects:
        ground = obj.get("ground")
        if not ground:
            continue
        gx, gy = float(ground[0]), float(ground[1])
        x, z = _lat(gx), _depth(gy)
        label = str(obj.get("label", "object"))
        height = OBJECT_HEIGHT_M.get(label, 1.5)
        colour = (C_IN_ZONE if obj.get("in_zone")
                  else C_APPROACHING if obj.get("approaching") else C_CLEAR)
        eta = obj.get("eta")
        dwell = float(obj.get("dwell") or 0.0)
        text = f"#{obj.get('track_id', '?')} {label}"
        if obj.get("in_zone") and dwell:
            text += f" · {dwell:.1f}s in zone"
        if obj.get("approaching") and not obj.get("in_zone") and eta is not None:
            text += f" · ETA {eta:.1f}s"
        stems.append((x, z, height, colour))
        # Long dwell widens the glow — an operator sees "has been sitting there" at a glance.
        heads.append({
            "x": x, "y": height, "z": z, "text": text,
            "size": max(7, min(16, 5 + 8 * float(obj.get("confidence", 0.5))
                               + min(4.0, dwell))),
            "symbol": OBJECT_SYMBOL.get(label, "circle"), "colour": colour,
        })
        trail = obj.get("trail") or []
        if len(trail) >= 2:
            tx, ty, tz = [], [], []
            for px, py in trail:
                tx.append(_lat(px))
                ty.append(0.03)
                tz.append(_depth(py))
            trail_traces.append(go.Scatter3d(
                x=tx, y=ty, z=tz, mode="lines", line=dict(color=colour, width=2),
                customdata=[f"#{obj.get('track_id', '?')} {label}"] * len(tx),
                hovertemplate="%{customdata} recent path<extra></extra>",
                showlegend=False,
            ))
        entry = obj.get("entry_norm")
        if obj.get("approaching") and entry and not obj.get("in_zone"):
            ex, ez = _lat(float(entry[0])), _depth(float(entry[1]))
            eta_text = f"ETA {eta:.1f}s" if eta is not None else "closing in"
            ray_traces.append(go.Scatter3d(
                x=[x, ex], y=[0.06, 0.06], z=[z, ez], mode="lines+text",
                line=dict(color=C_APPROACHING, width=3, dash="dash"),
                text=["", eta_text], textposition="middle center",
                textfont=dict(color=C_APPROACHING, size=10, family="JetBrains Mono"),
                hoverinfo="skip", showlegend=False,
            ))
    for trace in trail_traces:
        fig.add_trace(trace)
    for trace in ray_traces:
        fig.add_trace(trace)
    if heads:
        stem_x, stem_y, stem_z, stem_c = [], [], [], []
        for x, z, height, colour in stems:
            stem_x += [x, x, None]
            stem_y += [0.0, height, None]
            stem_z += [z, z, None]
            stem_c += [colour, colour, colour]
        fig.add_trace(go.Scatter3d(
            x=stem_x, y=stem_y, z=stem_z, mode="lines",
            line=dict(color=stem_c, width=3),
            hoverinfo="skip", showlegend=False,
        ))
        fig.add_trace(go.Scatter3d(
            x=[h["x"] for h in heads],
            y=[h["y"] for h in heads], z=[h["z"] for h in heads],
            mode="markers+text",
            marker=dict(size=[h["size"] for h in heads],
                        color=[h["colour"] for h in heads],
                        symbol=[h["symbol"] for h in heads],
                        line=dict(width=1, color="rgba(255,255,255,0.5)")),
            text=[h["text"] for h in heads], textposition="top center",
            textfont=dict(size=10, color="#d7e5f4", family="JetBrains Mono"),
            showlegend=False,
        ))

    # Camera position ------------------------------------------------------------------
    fig.add_trace(go.Scatter3d(
        x=[0], y=[2.3], z=[-0.7], mode="markers+text",
        marker=dict(size=7, color=C_CLEAR, symbol="square"),
        text=["CAM 01"], textposition="bottom center",
        textfont=dict(size=9, color=C_CLEAR, family="JetBrains Mono"),
        hoverinfo="skip", showlegend=False,
    ))

    fig.update_layout(
        height=460, margin=dict(l=0, r=0, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        # uirevision keeps the operator's orbit/zoom across data refreshes — without it
        # every update reset the camera, which read as the scene "blinking".
        uirevision="zone-twin-lock",
        font=dict(color="#93a5bc", size=10, family="Inter, sans-serif"),
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(visible=False, range=[-hw - 1, hw + 1]),
            yaxis=dict(visible=False, range=[0, 4.6]),
            zaxis=dict(visible=False, range=[-1.4, d + 1.4]),
            aspectmode="data",
            camera=dict(eye=dict(x=0.55, y=1.02, z=-1.05),
                        center=dict(x=0, y=-0.3, z=0.45),
                        up=dict(x=0, y=1, z=0)),
        ),
    )
    return fig


def zone_3d_scene(zone, objects, approach: bool) -> None:
    """Render the 3D twin, rebuilding the figure only when the scene actually changes."""
    sig = (
        tuple((round(float(x), 3), round(float(y), 3)) for x, y in zone),
        bool(approach),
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
        st.session_state["scene_fig"] = zone_scene_figure(zone, objects, approach)
    st.plotly_chart(
        st.session_state["scene_fig"], config={"displayModeBar": False},
        key="zone_scene_chart",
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
        line=dict(color="#43d7ee", width=2), fillcolor="rgba(67,215,238,0.08)",
        text=times, hovertemplate="%{text}<br>score %{y}<extra></extra>",
        showlegend=False,
    ))
    figure.add_hline(y=25, line_color="#ffb64d", line_width=1, line_dash="dot",
                     annotation_text="CAUTION 25", annotation_font_size=9,
                     annotation_font_color="#ffb64d")
    figure.add_hline(y=75, line_color="#ff5470", line_width=1, line_dash="dot",
                     annotation_text="HIGH 75", annotation_font_size=9,
                     annotation_font_color="#ff5470")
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
                        color_discrete_sequence=["#ff9e4a"])
        st.plotly_chart(_style(figure, height=260), width="stretch")
