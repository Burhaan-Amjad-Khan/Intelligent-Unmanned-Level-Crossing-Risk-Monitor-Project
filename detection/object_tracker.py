"""Small IoU tracker: stable IDs across frames, no external dependency.

Each track keeps a short ring buffer of ground-point samples so the trajectory
module can estimate motion and predict danger-zone entries.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from detection.detector import Detection
from detection.trajectory import MAX_HISTORY_POINTS, ground_point_of


@dataclass
class Track:
    track_id: int
    label: str
    confidence: float
    bbox: tuple[int, int, int, int]
    first_seen: float
    last_seen: float
    in_zone: bool = False
    zone_since: float | None = None
    ground_history: list[tuple[float, tuple[int, int]]] = field(default_factory=list)

    def dwell(self, now: float) -> float:
        return max(0.0, now - self.zone_since) if self.zone_since is not None else 0.0

    def observe_ground(self, bbox, now: float) -> None:
        """Record this frame's ground contact point for trajectory prediction."""
        self.ground_history.append((now, ground_point_of(bbox)))
        if len(self.ground_history) > MAX_HISTORY_POINTS:
            del self.ground_history[: len(self.ground_history) - MAX_HISTORY_POINTS]


def iou(first, second) -> float:
    ax1, ay1, ax2, ay2 = first
    bx1, by1, bx2, by2 = second
    width = max(0, min(ax2, bx2) - max(ax1, bx1))
    height = max(0, min(ay2, by2) - max(ay1, by1))
    intersection = width * height
    if intersection <= 0:
        return 0.0
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - intersection
    return intersection / union if union > 0 else 0.0


class IouTracker:
    """Greedy same-class IoU association, adequate for dashboard visualisation."""

    def __init__(self, iou_threshold: float = 0.3, max_age: float = 1.5, max_tracks: int = 40):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.max_tracks = max_tracks
        self.tracks: dict[int, Track] = {}
        self._next_id = 1

    def reset(self) -> None:
        self.tracks.clear()
        self._next_id = 1

    def update(self, detections: Iterable[Detection], now: float) -> list[Track]:
        detections = list(detections)
        pairs = []
        for detection_index, detection in enumerate(detections):
            for track in self.tracks.values():
                if track.label != detection.label:
                    continue
                score = iou(detection.bbox, track.bbox)
                if score >= self.iou_threshold:
                    pairs.append((score, detection_index, track.track_id))
        pairs.sort(reverse=True)

        used_detections, used_tracks = set(), set()
        matched: dict[int, Detection] = {}
        for _score, detection_index, track_id in pairs:
            if detection_index in used_detections or track_id in used_tracks:
                continue
            used_detections.add(detection_index)
            used_tracks.add(track_id)
            matched[track_id] = detections[detection_index]

        active: list[Track] = []
        for track_id, detection in matched.items():
            track = self.tracks[track_id]
            track.bbox, track.confidence, track.last_seen = detection.bbox, detection.confidence, now
            track.observe_ground(detection.bbox, now)
            active.append(track)

        for index, detection in enumerate(detections):
            if index in used_detections:
                continue
            if len(self.tracks) >= self.max_tracks:
                break
            track = Track(self._next_id, detection.label, detection.confidence,
                          detection.bbox, now, now)
            self.tracks[track.track_id] = track
            track.observe_ground(detection.bbox, now)
            self._next_id += 1
            active.append(track)

        for track_id in [tid for tid, track in self.tracks.items() if now - track.last_seen > self.max_age]:
            del self.tracks[track_id]

        return active
