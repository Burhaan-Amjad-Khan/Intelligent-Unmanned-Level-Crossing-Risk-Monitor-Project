from pathlib import Path

from detection import detector
from detection.detector import Detection, YOLODetector
from monitoring.camera import VideoSource


def test_import_failure_is_remembered_not_retried():
    """A failed torch import must not be re-attempted on the next rerun.

    Re-importing torch after a failed import crashes with "torch can only be
    initialized once per process", which masked the real error on Windows.
    """
    detector._IMPORT_FAILURE["message"] = "original cause kept"
    try:
        d = YOLODetector()
        assert d.load() is False
        assert d.status == "unavailable"
        assert d.error == "original cause kept"
    finally:
        detector._IMPORT_FAILURE.clear()


def test_smart_app_control_failure_gets_an_actionable_hint():
    hint = detector._friendly_import_note(
        "OSError: [WinError 4551] An Application Control policy has blocked this file.")
    assert "Smart App Control" in hint
    assert "App & browser control" in hint


def test_other_import_failures_get_no_hint():
    assert detector._friendly_import_note("No module named 'ultralytics'") == ""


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
