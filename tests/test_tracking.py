from detection.detector import Detection
from detection.object_tracker import IouTracker, iou


def test_iou_bounds():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0


def test_stable_id_across_frames():
    tracker = IouTracker()
    first = tracker.update([Detection("car", 0.9, (0, 0, 100, 100))], 0.0)[0]
    second = tracker.update([Detection("car", 0.9, (5, 5, 105, 105))], 0.1)[0]
    assert first.track_id == second.track_id
    assert second.confidence == 0.9


def test_new_object_gets_a_new_id():
    tracker = IouTracker()
    first = tracker.update([Detection("car", 0.9, (0, 0, 100, 100))], 0.0)[0]
    second = tracker.update([Detection("car", 0.9, (400, 400, 500, 500))], 0.1)[0]
    assert first.track_id != second.track_id


def test_classes_are_not_matched():
    tracker = IouTracker()
    car = tracker.update([Detection("car", 0.9, (0, 0, 100, 100))], 0.0)[0]
    person = tracker.update([Detection("person", 0.9, (0, 0, 100, 100))], 0.1)[0]
    assert car.track_id != person.track_id


def test_tracks_expire_after_max_age():
    tracker = IouTracker(max_age=1.0)
    tracker.update([Detection("car", 0.9, (0, 0, 100, 100))], 0.0)
    assert tracker.update([], 2.0) == []
    assert tracker.tracks == {}


def test_dwell_tracks_zone_entry_time():
    tracker = IouTracker()
    track = tracker.update([Detection("car", 0.9, (0, 0, 100, 100))], 10.0)[0]
    assert track.dwell(10.0) == 0.0
    track.zone_since = 10.0
    assert track.dwell(13.5) == 3.5
