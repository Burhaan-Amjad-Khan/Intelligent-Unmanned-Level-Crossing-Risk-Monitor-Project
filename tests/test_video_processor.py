import numpy as np

from config.settings import DEFAULT_ZONE
from detection.detector import Detection
from monitoring.video_processor import VideoProcessor

FRAME = np.zeros((480, 640, 3), dtype=np.uint8)
LEFT_HALF = [(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)]


def test_zone_entry_and_exit_transitions():
    processor = VideoProcessor()
    inside = [Detection("car", 0.9, (50, 50, 350, 450))]
    result = processor.process(FRAME, LEFT_HALF, detections=inside, now=0.0)
    assert [obj["in_zone"] for obj in result.objects] == [True]
    assert [item["kind"] for item in result.transitions] == ["ZONE_ENTRY"]

    result = processor.process(FRAME, LEFT_HALF, detections=inside, now=5.0)
    assert result.transitions == []
    assert result.objects[0]["dwell"] == 5.0

    outside = [Detection("car", 0.9, (200, 50, 500, 450))]
    result = processor.process(FRAME, LEFT_HALF, detections=outside, now=6.0)
    assert [item["kind"] for item in result.transitions] == ["ZONE_EXIT"]
    assert result.objects[0]["in_zone"] is False


def test_frame_is_annotated_and_not_mutated():
    processor = VideoProcessor()
    pristine = FRAME.copy()
    result = processor.process(FRAME, DEFAULT_ZONE, detections=[], now=0.0)
    assert result.frame is not None and result.frame.shape == FRAME.shape
    assert np.array_equal(FRAME, pristine)
    assert result.frame.sum() > 0


def test_missing_frame_is_handled():
    result = VideoProcessor().process(None, DEFAULT_ZONE)
    assert result.frame is None
    assert result.assessment.state == "SAFE"


def test_confidence_filter_applies_to_supplied_detections():
    processor = VideoProcessor()
    low = [Detection("car", 0.20, (50, 50, 350, 450))]
    result = processor.process(FRAME, DEFAULT_ZONE, confidence=0.5, detections=low, now=0.0)
    assert result.objects == []


def test_approach_input_raises_the_risk():
    processor = VideoProcessor()
    inside = [Detection("person", 0.9, (260, 300, 390, 440))]
    result = processor.process(FRAME, DEFAULT_ZONE, detections=inside,
                               approach=True, approach_source="SIMULATED FEED", now=0.0)
    assert result.assessment.state == "HIGH RISK"
    assert result.approach is True


def test_objects_in_zone_are_listed_first():
    processor = VideoProcessor()
    detections = [
        Detection("car", 0.9, (10, 10, 60, 40)),
        Detection("person", 0.9, (280, 330, 330, 440)),
    ]
    result = processor.process(FRAME, DEFAULT_ZONE, detections=detections, now=0.0)
    assert result.objects[0]["label"] == "person"
    assert result.objects[0]["in_zone"] is True


def test_source_is_marked_simulated_for_demo_frames():
    processor = VideoProcessor()
    inside = [Detection("car", 0.9, (280, 330, 330, 440), "SIMULATED")]
    result = processor.process(FRAME, DEFAULT_ZONE, detections=inside,
                               source_label="DEMO SCENE (SIMULATED)", now=0.0)
    assert result.objects[0]["source"] == "SIMULATED"
