from pathlib import Path

from detection.detector import Detection, YOLODetector
from monitoring.camera import VideoSource


def test_empty_frame_reports_a_clear_error():
    detector = YOLODetector("does-not-exist.pt")
    assert detector.detect(None) == []
    assert "Empty frame" in detector.error


def test_detection_source_defaults_to_real_yolo():
    detection = Detection("car", 0.9, (0, 0, 10, 10))
    assert detection.source == "REAL_YOLO"


def test_missing_video_file_message(tmp_path: Path):
    source = VideoSource()
    target = tmp_path / "missing.mp4"
    assert source.open(str(target)) is False
    assert "not found" in source.description


def test_unsupported_video_extension_message(tmp_path: Path):
    source = VideoSource()
    target = tmp_path / "clip.txt"
    target.write_text("not a video", encoding="utf-8")
    assert source.open(str(target)) is False
    assert "Unsupported file type" in source.description


def test_reading_without_a_source_is_safe():
    assert VideoSource().read() == (False, None)
