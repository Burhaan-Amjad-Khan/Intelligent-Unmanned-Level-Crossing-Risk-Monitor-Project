import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def is_cloud() -> bool:
    if os.getenv("STREAMLIT_RUNTIME_ENVIRONMENT", "").lower() == "cloud":
        return True
    return Path("/home/appuser").exists()


def _writable_data_dir() -> Path:
    candidates = [ROOT / "data", Path("/tmp/crossing_monitor")]
    for path in candidates:
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".writable"
            probe.write_text("ok", encoding="utf-8")
            return path
        except OSError:
            continue
    return candidates[-1]


DATA_DIR = _writable_data_dir()
DATABASE_PATH = DATA_DIR / "crossing_monitor.db"
MODEL_NAME = "yolo11n.pt"
SUPPORTED_CLASSES = {"person", "bicycle", "car", "motorcycle", "bus", "truck", "train"}
DEFAULT_CONFIDENCE = 0.45
DEFAULT_ZONE = [(0.28, 0.42), (0.72, 0.42), (0.88, 0.92), (0.12, 0.92)]
ALERT_COOLDOWN_SECONDS = 12
APP_TITLE = "Intelligent Unmanned Level-Crossing Risk Monitor"
PROJECT_ID = "ISET_IP - 028"
APP_TAGLINE = "Visual situational awareness for unmanned crossings"
SAFETY_NOTICE = (
    "Educational computer-vision prototype. Not certified railway safety equipment. "
    "Never operate barriers, signals, or train movements from this dashboard."
)
