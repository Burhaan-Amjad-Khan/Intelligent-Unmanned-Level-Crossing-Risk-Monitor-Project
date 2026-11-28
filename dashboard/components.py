"""Reusable dashboard pieces: header, risk card, tables and charts."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import streamlit as st

from config.settings import PROJECT_ID

STATE_COLOURS = {"SAFE": "#3ddc97", "CAUTION": "#f5c451", "HIGH RISK": "#ff6078"}
_STYLES = {"SAFE": "safe", "CAUTION": "caution", "HIGH RISK": "high"}


def page_header(title: str, subtitle: str, pills=()) -> None:
    chips = "".join(f'<span class="pill {kind}">{label}</span>' for label, kind in pills)
    st.markdown(
        f'<header class="page-head"><div class="eyebrow">{PROJECT_ID}</div>'
        f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>"
        f'<div class="pill-row">{chips}</div></header>',
        unsafe_allow_html=True,
    )


def risk_panel(assessment) -> None:
    style = _STYLES.get(assessment.state, "safe")
    factors = "".join(f"<li>{html.escape(str(factor))}</li>" for factor in assessment.factors)
    st.markdown(
        f'<section class="risk-card {style}">'
        '<div class="risk-top"><span class="risk-dot"></span>'
        f'<span class="risk-label">{assessment.state}</span>'
        f'<span class="risk-score">{assessment.score}<small>/100</small></span></div>'
        f'<div class="risk-bar"><span style="width:{assessment.score}%"></span></div>'
        f'<ul class="risk-factors">{factors}</ul></section>',
        unsafe_allow_html=True,
    )


def objects_table(objects) -> None:
    if not objects:
        st.markdown(
            '<p class="small-note">No supported road user in view. Supported classes: '
            "person, bicycle, car, motorcycle, bus, truck.</p>",
            unsafe_allow_html=True,
        )
        return
    frame = pd.DataFrame([
        {
            "ID": f"#{obj['track_id']}",
            "Class": str(obj["label"]).title(),
            "Conf": f"{float(obj['confidence']):.0%}",
            "Zone": "yes" if obj["in_zone"] else "no",
            "Dwell": f"{float(obj['dwell']):.1f}s" if obj["in_zone"] else "—",
        }
        for obj in objects
    ])
    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
        height=min(240, 40 + 32 * len(frame)),
        column_config={
            "ID": st.column_config.TextColumn("ID", width="small"),
            "Class": st.column_config.TextColumn("Class", width="small"),
            "Conf": st.column_config.TextColumn("Conf", width="small"),
            "Zone": st.column_config.TextColumn("Zone", width="small"),
            "Dwell": st.column_config.TextColumn("Dwell", width="small"),
        },
    )


def history_table(rows) -> None:
    if not rows:
        st.markdown(
            '<div class="empty-stage"><strong>No events recorded yet</strong>'
            "Start the demo scene or a live source to record risk states and zone transitions."
            "</div>",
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
    columns = ["Time", "Event", "Risk", "Score", "Source", "Objects", "Detail", "Dwell (s)", "Explanation"]
    st.dataframe(frame[columns], hide_index=True, width="stretch", height=420)


def _style(figure, height: int = 300):
    figure.update_layout(
        height=height,
        margin=dict(l=16, r=12, t=46, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(17,26,35,0.75)",
        font=dict(color="#e6eef6", size=12),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        title_font=dict(size=13),
    )
    figure.update_xaxes(gridcolor="rgba(35,49,64,0.7)", zeroline=False, title_font=dict(size=11))
    figure.update_yaxes(gridcolor="rgba(35,49,64,0.7)", zeroline=False, title_font=dict(size=11))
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
        figure = px.bar(counts, x="Risk", y="Events", color="Risk",
                        color_discrete_map=STATE_COLOURS, title="Events by risk level",
                        text="Events")
        st.plotly_chart(_style(figure), width="stretch")
    with right:
        figure = px.line(frame.sort_values("timestamp"), x="timestamp", y="risk_score",
                         color="risk_level", markers=True, color_discrete_map=STATE_COLOURS,
                         title="Risk score timeline", labels={"risk_score": "Score", "timestamp": ""})
        st.plotly_chart(_style(figure), width="stretch")

    classes = (frame["objects"].str.replace(r"#\d+", "", regex=True)
               .str.split(", ").explode().str.strip().str.title())
    classes = classes[classes != "None"].value_counts().head(8).reset_index()
    classes.columns = ["Object", "Events"]
    if not classes.empty:
        figure = px.bar(classes, x="Events", y="Object", orientation="h",
                        title="Object classes in recorded events",
                        color_discrete_sequence=["#f2b544"])
        st.plotly_chart(_style(figure, height=280), width="stretch")
