"""Reusable dashboard pieces: header, telemetry, risk card, lists and charts."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import streamlit as st

from config.settings import PROJECT_ID

STATE_COLOURS = {"SAFE": "#3ecf8e", "CAUTION": "#f2b544", "HIGH RISK": "#f2556d"}
TONES = {"SAFE": "safe", "CAUTION": "caution", "HIGH RISK": "high"}


def _chip(label: str, tone: str = "") -> str:
    return f'<span class="chip {tone}"><i></i>{html.escape(str(label))}</span>'


def topbar(chips=()) -> None:
    chip_html = "".join(_chip(label, tone) for label, tone in chips)
    st.markdown(
        '<div class="topbar"><div class="tb-left"><div class="tb-mark">LC</div>'
        '<div><div class="tb-name">Intelligent Unmanned Level-Crossing Risk Monitor</div>'
        f'<div class="tb-meta">{PROJECT_ID} · camera-based risk awareness</div></div></div>'
        f'<div class="tb-right">{chip_html}</div></div>',
        unsafe_allow_html=True,
    )


def page_intro(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="page-intro"><h1>{html.escape(title)}</h1>'
        f"<p>{html.escape(subtitle)}</p></div>",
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
    st.markdown(
        f'<section class="risk-panel {tone}" style="--tone:var(--{tone})">'
        '<div class="risk-head">'
        f'<div class="gauge" style="--pct:{assessment.score}"><b>{assessment.score}'
        "<small>/100</small></b></div>"
        f'<div><div class="risk-state">{assessment.state}</div>'
        f'<div class="risk-time">updated {stamp}</div></div>'
        "</div>"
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


def _style(figure, height: int = 280):
    figure.update_layout(
        height=height,
        margin=dict(l=14, r=10, t=42, b=14),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(17,24,33,0.6)",
        font=dict(color="#e8eef6", size=11, family="Inter, sans-serif"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        title_font=dict(size=12),
    )
    figure.update_xaxes(gridcolor="rgba(34,48,63,0.8)", zeroline=False,
                        title_font=dict(size=10))
    figure.update_yaxes(gridcolor="rgba(34,48,63,0.8)", zeroline=False,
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
                        color_discrete_sequence=["#e8b33f"])
        st.plotly_chart(_style(figure, height=260), width="stretch")
