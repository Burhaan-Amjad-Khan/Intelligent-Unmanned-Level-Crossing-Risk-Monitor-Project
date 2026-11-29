"""Central configuration for the Intelligent Unmanned Level-Crossing Risk Monitor."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP_TITLE = "Intelligent Unmanned Level-Crossing Risk Monitor"
APP_TAGLINE = "Camera-based risk awareness for unmanned railway level crossings"
PROJECT_ID = "ISET_IP - 028"
SAFETY_NOTICE = (
    "Educational computer-vision prototype. Not certified railway safety equipment and not "
    "connected to barriers, signals or train control. Never use it to operate railway infrastructure."
)

# --- Detection -----------------------------------------------------------------
MODEL_NAME = "yolo11n.pt"
CONFIDENCE_DEFAULT = 0.35
CONFIDENCE_RANGE = (0.10, 0.90)
SUPPORTED_CLASSES = ("person", "bicycle", "car", "motorcycle", "bus", "truck", "train")
VULNERABLE_CLASSES = frozenset({"person", "bicycle", "motorcycle"})

# --- Danger zone (normalized 0..1 coordinates, perspective road below the rails) -
DEFAULT_ZONE = ((0.30, 0.40), (0.70, 0.40), (0.90, 0.94), (0.10, 0.94))
ZONE_PRESETS = {
    "Approach and crossing (default)": DEFAULT_ZONE,
    "Crossing deck only": ((0.34, 0.39), (0.66, 0.39), (0.74, 0.53), (0.26, 0.53)),
    "Full road width": ((0.18, 0.40), (0.82, 0.40), (0.96, 0.96), (0.04, 0.96)),
}

# --- Risk engine ---------------------------------------------------------------
CAUTION_SCORE = 25
HIGH_RISK_SCORE = 75

# --- Runtime -------------------------------------------------------------------
ALERT_COOLDOWN_SECONDS = 8
EVENT_REPEAT_SECONDS = 20
HISTORY_LIMIT = 400
# The panel is a reader of the background pipeline, so it can refresh faster than the old 0.4 s.
FRAME_INTERVAL_SECONDS = 0.2
FRAME_DISPLAY_WIDTH = 720
FRAME_JPEG_QUALITY = 72


def is_cloud() -> bool:
    """True on hosted Streamlit runtimes where a host webcam cannot exist."""
    if os.getenv("STREAMLIT_RUNTIME_ENVIRONMENT", "").strip().lower() in {"cloud", "1", "true"}:
        return True
    return Path("/home/appuser").exists()


def _writable(directory: Path) -> bool:
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / ".writable"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def data_dir() -> Path:
    """Project data folder when writable, otherwise a temporary fallback."""
    for candidate in (ROOT / "data", Path("/tmp/crossing_monitor")):
        if _writable(candidate):
            return candidate
    return Path("/tmp/crossing_monitor")


def database_path() -> Path:
    override = os.getenv("CROSSING_DB_PATH", "").strip()
    return Path(override) if override else data_dir() / "crossing_monitor.db"
