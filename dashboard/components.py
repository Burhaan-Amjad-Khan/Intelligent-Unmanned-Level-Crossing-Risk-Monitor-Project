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