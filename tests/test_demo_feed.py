import numpy as np
import pytest

from config.settings import DEFAULT_ZONE
from monitoring.video_processor import VideoProcessor
from simulation.demo_feed import CANVAS, SCENARIOS, DemoFeed


def test_scenarios_are_documented_and_long_enough():
    assert SCENARIOS
    for scenario in SCENARIOS.values():
        assert scenario.duration >= 15
        assert scenario.brief and scenario.actors


def test_unknown_scenario_is_rejected():
    with pytest.raises(ValueError, match="Unknown demonstration scenario"):
        DemoFeed("Not a scenario")


def test_frames_are_deterministic():
    feed = DemoFeed("Passing traffic")
    first, second = feed.frame_at(4.0), feed.frame_at(4.0)
    assert first.frame.shape == (CANVAS[1], CANVAS[0], 3)
    assert np.array_equal(first.frame, second.frame)
    assert [det.bbox for det in first.detections] == [det.bbox for det in second.detections]


def test_every_detection_is_labelled_simulated():
    packet = DemoFeed("Train approach + blocked crossing").frame_at(15.0)
    assert packet.detections
    assert all(det.source == "SIMULATED" for det in packet.detections)


def test_train_approach_is_a_flag_not_a_detection():
    packet = DemoFeed("Train approach + blocked crossing").frame_at(15.0)
    assert packet.approach is True
    assert all(det.label != "train" for det in packet.detections)


def test_approach_plus_occupancy_reaches_high_risk():
    feed = DemoFeed("Train approach + blocked crossing")
    packet = feed.frame_at(15.0)
    result = VideoProcessor().process(
        packet.frame, DEFAULT_ZONE, detections=packet.detections,
        approach=packet.approach, approach_source="SIMULATED FEED",
        source_label="DEMO SCENE (SIMULATED)", now=15.0)
    assert result.assessment.state == "HIGH RISK"
    assert any(obj["in_zone"] for obj in result.objects)


def test_clear_crossing_scenario_starts_safe():
    packet = DemoFeed("Simulated train approach").frame_at(0.0)
    result = VideoProcessor().process(
        packet.frame, DEFAULT_ZONE, detections=packet.detections,
        approach=packet.approach, approach_source="SIMULATED FEED", now=0.0)
    assert result.assessment.state == "SAFE"
