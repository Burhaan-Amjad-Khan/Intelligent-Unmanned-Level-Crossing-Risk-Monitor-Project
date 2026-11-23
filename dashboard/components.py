import pandas as pd
import plotly.express as px
import streamlit as st

COLORS = {"SAFE": "#34d399", "CAUTION": "#fbbf24", "HIGH RISK": "#fb7185"}
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(16,24,38,0.9)",
    font=dict(color="#e8eef7", family="IBM Plex Sans, sans-serif"),
    margin=dict(l=30, r=20, t=50, b=30),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
)


def risk_banner(assessment) -> None:
    key = "HIGH" if assessment.state == "HIGH RISK" else assessment.state
    st.markdown(
        f"""
        <div class="risk-banner risk-{key}">
          <div class="risk-led"></div>
          <div>
            <div class="risk-kicker">Current risk priority</div>
            <div class="risk-state">{assessment.state} — {assessment.score}/100</div>
            <div class="risk-reason">{assessment.reason}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_row(assessment, object_count, occupied, alert_count) -> None:
    st.markdown(
        f"""
        <div class="metric-grid">
          <div class="metric-card"><div class="metric-label">Risk score</div><div class="metric-value">{assessment.score}<span>/100</span></div></div>
          <div class="metric-card"><div class="metric-label">Tracked objects</div><div class="metric-value">{object_count}</div></div>
          <div class="metric-card"><div class="metric-label">Zone occupied</div><div class="metric-value">{"YES" if occupied else "NO"}</div></div>
          <div class="metric-card"><div class="metric-label">Recorded events</div><div class="metric-value">{alert_count}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_pills(items: list[tuple[str, str]]) -> None:
    chips = []
    for label, kind in items:
        chips.append(f'<span class="pill {kind}">{label}</span>')
    st.markdown(f'<div class="pill-row">{"".join(chips)}</div>', unsafe_allow_html=True)


def analytics(events) -> None:
    if not events:
        st.info("No recorded events yet. Run a simulation or start live monitoring to populate history.")
        return
    df = pd.DataFrame(events)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    left, right = st.columns(2)
    hist = px.histogram(
        df,
        x="risk_level",
        color="risk_level",
        color_discrete_map=COLORS,
        title="Risk distribution",
    )
    hist.update_layout(**PLOTLY_LAYOUT, bargap=0.25)
    line = px.line(
        df.sort_values("timestamp"),
        x="timestamp",
        y="risk_score",
        color="risk_level",
        color_discrete_map=COLORS,
        title="Risk score timeline",
        markers=True,
    )
    line.update_layout(**PLOTLY_LAYOUT)
    with left:
        st.plotly_chart(hist, use_container_width=True)
    with right:
        st.plotly_chart(line, use_container_width=True)
    classes = px.histogram(
        df.dropna(subset=["object_class"]),
        x="object_class",
        title="Detected / simulated object classes",
        color_discrete_sequence=["#5eead4"],
    )
    classes.update_layout(**PLOTLY_LAYOUT)
    st.plotly_chart(classes, use_container_width=True)
