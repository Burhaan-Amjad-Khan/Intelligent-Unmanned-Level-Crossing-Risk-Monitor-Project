"""Ultralytics YOLO wrapper. Only genuine model output is returned."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import cv2
import numpy as np

from config.settings import MODEL_NAME, SUPPORTED_CLASSES

# Detection runs on a copy downsized to this width: large uploads cost decode time, not accuracy.
MAX_INFERENCE_WIDTH = 960


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    bbox: tuple[int, int, int, int]
    source: str = "REAL_YOLO"


class YOLODetector:
    """Lazily loaded YOLO detector with human-readable failure states."""

    def __init__(self, model_name: str = MODEL_NAME):
        self.model_name = model_name
        self.model = None
        self.error: str | None = None
        self.status = "not loaded"

    @property
    def ready(self) -> bool:
        return self.model is not None

    def load(self) -> bool:
        if self.model is not None:
            return True
        try:
            from ultralytics import YOLO

            self.model = YOLO(self.model_name)
            self.status, self.error = "loaded", None
            self._warm_up()
        except Exception as exc:  # ImportError, download failure, corrupt weights
            self.status = "unavailable"
            self.error = (
                f"YOLO could not start ({type(exc).__name__}: {exc}). "
                f"Install 'ultralytics' and allow the one-time download of '{self.model_name}', "
                "or use the built-in demo scene which needs no model file."
            )
        return self.model is not None

    def _warm_up(self) -> None:
        """The first inference costs several seconds; run it while the UI still shows a spinner."""
        try:
            self.model(np.zeros((480, 640, 3), dtype=np.uint8), conf=0.35, verbose=False)
        except Exception:
            pass  # a failed warm-up must not disable a model that loaded fine

    def detect(self, frame: np.ndarray | None, confidence: float = 0.35) -> List[Detection]:
        if frame is None or getattr(frame, "size", 0) == 0:
            self.error = "Empty frame received from the video source."
            return []
        if not self.load():
            return []
        try:
            height, width = frame.shape[:2]
            scale = 1.0
            if max(height, width) > MAX_INFERENCE_WIDTH:
                scale = MAX_INFERENCE_WIDTH / max(height, width)
                frame = cv2.resize(
                    frame,
                    (max(1, int(width * scale)), max(1, int(height * scale))),
                    interpolation=cv2.INTER_AREA,
                )
            result = self.model(frame, conf=float(confidence), verbose=False)[0]
            names = result.names
            detections: list[Detection] = []
            boxes = result.boxes
            if boxes is None:
                return []
            for box in boxes:
                label = str(names[int(box.cls[0])])
                if label not in SUPPORTED_CLASSES:
                    continue
                x1, y1, x2, y2 = (int(value) for value in box.xyxy[0].tolist())
                if scale != 1.0:
                    x1, y1, x2, y2 = (int(round(value / scale))
                                      for value in (x1, y1, x2, y2))
                detections.append(Detection(label, float(box.conf[0]), (x1, y1, x2, y2)))
            self.error = None
            return detections
        except Exception as exc:
            self.error = f"YOLO inference failed: {exc}"
            return []
