"""Deeper analytics for the history page: dwell, hourly activity and alerts.

The base risk charts live in ``components.analytics``; this module adds the
behaviour-focused views that answer "how bad, when and how often".
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components import _style

APPROACH_COLOURS = {"with approach": "#f2556d", "camera-only": "#5aa2f0"}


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
