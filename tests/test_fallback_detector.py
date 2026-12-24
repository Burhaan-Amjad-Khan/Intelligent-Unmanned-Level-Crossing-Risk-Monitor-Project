"""Motion fallback analyzer: OpenCV analysis when YOLO/torch cannot run."""

import numpy as np

from detection.fallback_detector import MotionAnalyzer

FRAME_W, FRAME_H = 640, 360


def _scene(moving: bool, x: int, y: int, w: int = 90, h: int = 55) -> np.ndarray:
    frame = np.full((FRAME_H, FRAME_W, 3), (30, 34, 40), np.uint8)
    if moving:
        frame[y:y + h, x:x + w] = (200, 210, 225)
    return frame


def test_first_frames_are_warmup_then_motion_is_boxed():
    analyzer = MotionAnalyzer()
    assert analyzer.load() is True and analyzer.ready is True
    assert analyzer.detect(_scene(False, 0, 0)) == []          # warm-up frame 1
    assert analyzer.detect(_scene(False, 0, 0)) == []          # warm-up frame 2
    moving = _scene(True, 120, 150)
    assert analyzer.detect(_scene(False, 0, 0)) == []          # background only
    detections = analyzer.detect(moving)                        # block appears
    assert detections, "a moving block must be detected"
    for det in detections:
        x1, y1, x2, y2 = det.bbox
        assert 0 <= x1 < x2 <= FRAME_W and 0 <= y1 < y2 <= FRAME_H
        assert det.source == "MOTION_FALLBACK"


def test_labels_are_supported_classes():
    analyzer = MotionAnalyzer()
    for _ in range(3):
        analyzer.detect(_scene(False, 0, 0))
    detections = analyzer.detect(_scene(True, 300, 180, w=120, h=50))
    assert detections
    assert all(det.label in {"person", "car", "truck", "bus", "motorcycle",
                             "bicycle", "train"} for det in detections)


def test_empty_frames_report_instead_of_crashing():
    analyzer = MotionAnalyzer()
    assert analyzer.detect(None) == []
    assert analyzer.detect(np.zeros((0, 0, 3), np.uint8)) == []


def test_reset_clears_the_background_model():
    analyzer = MotionAnalyzer()
    for _ in range(3):
        analyzer.detect(_scene(False, 0, 0))
    analyzer.reset()
    assert analyzer.detect(_scene(False, 0, 0)) == []  # warm-up again after reset
