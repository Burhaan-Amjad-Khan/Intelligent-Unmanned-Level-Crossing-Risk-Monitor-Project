"""Central configuration for the Intelligent Unmanned Level-Crossing Risk Monitor."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP_TITLE = "Intelligent Unmanned Level-Crossing Risk Monitor"
APP_TAGLINE = "Camera-based risk awareness for unmanned railway level crossings"
APP_VERSION = "2.2.0"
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
APPROACHING_BASE_SCORE = 25   # object heading towards the zone: attention level on its own
APPROACHING_PER_EXTRA = 5     # each additional approaching object
APPROACHING_MAX_OBJECTS = 4   # cap so a crowded frame cannot dominate the score
PREDICTION_HORIZON_SECONDS = 5.0   # look-ahead window for time-to-zone estimates
MIN_APPROACH_SPEED_RATIO = 0.015  # of frame height per second; slower drift is ignored

# --- Runtime -------------------------------------------------------------------
# Maximum frames per second the analysis pipeline scores. A 4K 30 fps clip does not
# need 30 inferences per second: capping the scored rate keeps laptops cool and the
# video smooth while the reader still plays the clip at its real speed.
ANALYSIS_TARGET_FPS = 12.0
ALERT_COOLDOWN_SECONDS = 8
EVENT_REPEAT_SECONDS = 20
HISTORY_LIMIT = 400
# The panel is a reader of the background pipeline, so it can refresh faster than the old 0.4 s.
FRAME_INTERVAL_SECONDS = 0.2
FRAME_DISPLAY_WIDTH = 720
FRAME_JPEG_QUALITY = 72


ASSETS_DIR = ROOT / "assets"
SAMPLE_CLIP_PARTS = tuple(sorted(ASSETS_DIR.glob("sample_crossing.mp4.b64.*")))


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


def log_dir() -> Path:
    """Folder for rotating application logs (data/logs, or the temp fallback)."""
    override = os.getenv("CROSSING_LOG_DIR", "").strip()
    if override:
        return Path(override)
    if _writable(ROOT / "data"):
        return ROOT / "data" / "logs"
    return Path("/tmp/crossing_monitor") / "logs"
