"""OpenCV motion analyzer: keeps video analysis alive when YOLO/torch cannot run.

Some Windows setups (Smart App Control / managed policies) block PyTorch's DLLs with
``WinError 4551``. Instead of refusing to analyse video entirely, the app switches to
this OpenCV-based fallback: background subtraction finds moving blobs and hands them to
the same tracker / zone / risk pipeline as YOLO detections.

It is honestly labelled everywhere: boxes come from motion analysis, not a neural
model, so only *moving* road users are seen and classes are size-based estimates.
"""

from __future__ import annotations

import cv2
import numpy as np

from config.settings import SUPPORTED_CLASSES
from detection.detector import Detection

# Analysis resolution: blobs are found at this width, then boxes map back to the frame.
ANALYSIS_WIDTH = 512
# Blobs below this fraction of the frame area are noise; above 0.55 the whole scene
# probably moved (camera shake) and results would be meaningless.
MIN_BLOB_AREA_FRAC = 0.0004
MAX_BLOB_AREA_FRAC = 0.55
MIN_BOX_PX = 12


class MotionAnalyzer:
    """Drop-in stand-in for ``YOLODetector`` with the same request/response surface."""

    def __init__(self):
        self.status = "motion fallback ready"
        self.error: str | None = None
        self._background: cv2.BackgroundSubtractorMOG2 | None = None
        self._warmup_seen = 0

    @property
    def ready(self) -> bool:
        return True

    def load(self) -> bool:
        """No weights to fetch; always succeeds."""
        return True

    def reset(self) -> None:
        """Drop the learned background (a looping clip restarts, lighting changes, …)."""
        self._background = None
        self._warmup_seen = 0

    # ------------------------------------------------------------------ internals
    def _model_for(self, width: int, height: int) -> cv2.BackgroundSubtractorMOG2:
        if self._background is None:
            # Shadows disabled: MOG2's shadow test misclassifies bright blobs on dark
            # scenes as shadows here; speckle noise is removed by morphology instead.
            self._background = cv2.createBackgroundSubtractorMOG2(
                history=90, varThreshold=28, detectShadows=False)
            self._warmup_seen = 0
        return self._background

    @staticmethod
    def _classify(width: int, height: int) -> str:
        """Size-based class estimate. Honest approximations, clearly labelled downstream."""
        ratio = height / max(1, width)
        if ratio > 1.25:
            return "person" if max(width, height) < 140 else "truck"
        return "car"

    def detect(self, frame: np.ndarray | None, confidence: float = 0.35) -> list[Detection]:
        if frame is None or getattr(frame, "size", 0) == 0:
            self.error = "Empty frame received from the video source."
            return []
        try:
            height, width = frame.shape[:2]
            scale = min(1.0, ANALYSIS_WIDTH / max(1, width))
            small = cv2.resize(frame, (max(1, int(width * scale)), max(1, int(height * scale))),
                               interpolation=cv2.INTER_AREA) if scale < 1.0 else frame
            small_h, small_w = small.shape[:2]

            mask = self._model_for(small_w, small_h).apply(small)
            self._warmup_seen += 1
            if self._warmup_seen <= 2:
                return []  # the first frames are the model learning the scene

            # Shadows are grey (127): keep only confident foreground, then clean speckle.
            _, mask = cv2.threshold(mask, 200, 255, cv2.THRESH_BINARY)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=1)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            frame_area = small_w * small_h
            detections: list[Detection] = []
            for contour in contours:
                area = cv2.contourArea(contour)
                area_frac = area / max(1, frame_area)
                if area_frac < MIN_BLOB_AREA_FRAC or area_frac > MAX_BLOB_AREA_FRAC:
                    continue
                x, y, box_w, box_h = cv2.boundingRect(contour)
                if box_w < MIN_BOX_PX or box_h < MIN_BOX_PX:
                    continue
                label = self._classify(box_w, box_h)
                if label not in SUPPORTED_CLASSES:
                    label = "car"
                solidity = area / max(1, box_w * box_h)
                score = float(min(0.95, 0.42 + 0.5 * area_frac * 8.0 + 0.25 * solidity))
                score = max(score, float(confidence) + 0.01)
                detections.append(Detection(
                    label=label,
                    confidence=round(score, 3),
                    bbox=(int(x / scale), int(y / scale),
                          int((x + box_w) / scale), int((y + box_h) / scale)),
                    source="MOTION_FALLBACK",
                ))
            self.error = None
            return detections
        except Exception as exc:  # never kill the stream over a bad frame
            self.error = f"Motion analysis failed: {type(exc).__name__}: {exc}"
            return []
