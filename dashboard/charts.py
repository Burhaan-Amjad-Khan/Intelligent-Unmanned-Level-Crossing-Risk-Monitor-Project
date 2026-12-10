"""Deeper analytics for the history page: dwell, hourly activity and alerts.

The base risk charts live in ``components.analytics``; this module adds the
behaviour-focused views that answer "how bad, when and how often".
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.components import _style

APPROACH_COLOURS = {"with approach": "#f2556d", "camera-only": "#5aa2f0"}
RISK_LANES = ("SAFE", "CAUTION", "HIGH RISK")
LANE_COLOURS = ["#3ecf8e", "#f2b544", "#f2556d"]


def _frame(rows) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"])
    return frame


def dwell_histogram(rows, bins: int = 14) -> None:
    """Distribution of how long road users stayed in the zone."""
    dwells = [float(row.get("dwell_seconds") or 0.0) for row in rows
              if row.get("event_type") in {"ZONE_EXIT", "ZONE_ENTRY"}]
    if not dwells:
        st.info("Zone entries and exits appear here once road users cross the danger zone.")
        return
    frame = pd.DataFrame({"dwell": dwells})
    figure = px.histogram(
        frame, x="dwell", nbins=bins,
        title="Dwell time inside the danger zone (s)",
        labels={"dwell": "Dwell time (s)", "count": "Events"},
        color_discrete_sequence=["#e8b33f"],
    )
    figure.update_layout(yaxis_title="Events")
    st.plotly_chart(_style(figure, height=260), width="stretch")


def _hourly_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """Hour-of-day x risk-level event counts, one row per (hour, risk) pair.

    An hour can hold several risk levels, so the hour column is deliberately not
    used as an index here: reindexing on it raised ``cannot reindex on an axis
    with duplicate labels`` the first time a real database had a SAFE and a
    HIGH RISK event within the same hour.
    """
    frame = frame.assign(
        hour=frame["timestamp"].dt.strftime("%H:00"),
    )
    counts = frame.groupby(["hour", "risk_level"]).size().unstack(fill_value=0)
    all_hours = [f"{hour:02d}:00" for hour in range(24)]
    counts = counts.reindex(all_hours, fill_value=0)
    for level in ("SAFE", "CAUTION", "HIGH RISK"):
        if level not in counts.columns:
            counts[level] = 0
    counts = counts.reset_index()
    return counts.melt(id_vars="hour", value_vars=["SAFE", "CAUTION", "HIGH RISK"],
                       var_name="risk_level", value_name="events")


def events_by_hour(rows) -> None:
    """When events happened, aggregated by hour of day."""
    if not rows:
        st.info("Hourly activity appears once events have been recorded.")
        return
    counts = _hourly_counts(_frame(rows))
    figure = px.bar(
        counts, x="hour", y="events", color="risk_level", barmode="stack",
        title="Events by hour of day",
        labels={"hour": "Hour", "events": "Events", "risk_level": "Risk"},
        color_discrete_map={"SAFE": "#3ecf8e", "CAUTION": "#f2b544", "HIGH RISK": "#f2556d"},
        category_orders={"risk_level": ["SAFE", "CAUTION", "HIGH RISK"]},
    )
    st.plotly_chart(_style(figure, height=300), width="stretch")


def risk_landscape_3d(rows) -> None:
    """3D risk landscape: event counts per hour of day and risk level as a surface.

    The three risk lanes run back-to-front (SAFE nearest, HIGH RISK furthest), so
    ridges in the surface are instantly visible: a spike at hour h shows when the
    crossing was most dangerous.
    """
    if not rows:
        st.info("The risk landscape appears once events have been recorded.")
        return
    frame = _frame(rows)
    counts = _hourly_counts(frame)
    z = [[0.0] * 24 for _ in RISK_LANES]
    for lane_index, lane in enumerate(RISK_LANES):
        lane_rows = counts[counts["risk_level"] == lane]
        for record in lane_rows.itertuples():
            hour = int(str(record.hour).split(":")[0])
            z[lane_index][hour] = float(record.events)
    peak = max(max(row) for row in z)
    hours = list(range(24))
    lanes = list(range(len(RISK_LANES)))
    figure = go.Figure(go.Surface(
        x=hours, y=lanes, z=z,
        colorscale=[[0.0, "#0e2a3f"], [0.55, "#2f7fa8"], [0.85, "#ffb64d"], [1.0, "#ff5470"]],
        showscale=False, opacity=0.94,
        hovertemplate="Hour %{x:02d}:00 · %{customdata}<br>%{z} events<extra></extra>",
        customdata=[[RISK_LANES[y] for _ in hours] for y in lanes],
        lighting=dict(ambient=0.6, diffuse=0.7, roughness=0.6),
    ))
    figure.update_layout(
        title="Risk landscape — events per hour and risk level (3D)",
        height=430, margin=dict(l=0, r=0, t=34, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#93a5bc", size=10, family="Inter, sans-serif"),
        uirevision="risk-landscape-lock",
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="Hour", tickvals=list(range(0, 24, 4)),
                       ticktext=[f"{hour:02d}" for hour in range(0, 24, 4)],
                       gridcolor="#1d2a3c", zerolinecolor="#1d2a3c"),
            yaxis=dict(title="Risk level", tickvals=lanes, ticktext=RISK_LANES,
                       gridcolor="#1d2a3c", zerolinecolor="#1d2a3c"),
            zaxis=dict(title="Events", gridcolor="#1d2a3c", zerolinecolor="#1d2a3c"),
            camera=dict(eye=dict(x=1.5, y=-1.6, z=0.9)),
        ),
    )
    if peak <= 0:
        st.caption("Events exist but none carry a recognized risk level yet.")
    st.plotly_chart(_style(figure, height=430), width="stretch")


def approach_donut(rows) -> None:
    """Share of events that carried a train-approach input."""
    if not rows:
        st.info("The approach split appears once events have been recorded.")
        return
    frame = _frame(rows)
    frame["approach_label"] = frame["approach"].map(
        {1: "with approach", 0: "camera-only"})
    frame["approach_label"] = frame["approach_label"].fillna(
        frame["approach"].map({True: "with approach", False: "camera-only"}))
    counts = frame["approach_label"].value_counts().reset_index()
    counts.columns = ["approach", "events"]
    counts = counts[counts["events"] > 0]
    figure = px.pie(
        counts, names="approach", values="events", hole=0.55,
        title="Events with vs. without approach input",
        color="approach", color_discrete_map=APPROACH_COLOURS,
    )
    figure.update_traces(textinfo="label+percent", textfont_size=11)
    st.plotly_chart(_style(figure, height=300), width="stretch")
