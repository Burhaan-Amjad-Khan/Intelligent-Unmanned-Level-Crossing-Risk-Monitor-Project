from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class ZoneResult:
    inside: bool
    normalized_centroid: tuple[float, float]


def parse_zone(text: str):
    """Parse `x,y; x,y; ...` normalized points and validate a polygon."""
    if not text or not text.strip():
        raise ValueError("Zone needs at least three normalized x,y points in the range 0-1.")
    points = []
    for pair in text.split(";"):
        pair = pair.strip()
        if not pair:
            continue
        parts = pair.split(",")
        if len(parts) != 2:
            raise ValueError("Each zone point must be written as x,y.")
        x, y = map(float, parts)
        points.append((x, y))
    if len(points) < 3 or any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in points):
        raise ValueError("Zone needs at least three normalized x,y points in the range 0-1.")
    return points


def contains(bbox, zone, width, height) -> ZoneResult:
    if width <= 0 or height <= 0:
        return ZoneResult(False, (0.0, 0.0))
    x1, y1, x2, y2 = bbox
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    polygon = np.array([(int(x * width), int(y * height)) for x, y in zone], dtype=np.int32)
    return ZoneResult(cv2.pointPolygonTest(polygon, (float(cx), float(cy)), False) >= 0, (cx / width, cy / height))


def draw_zone(frame, zone, color=(0, 215, 255)):
    h, w = frame.shape[:2]
    pts = np.array([(int(x * w), int(y * h)) for x, y in zone], np.int32)
    overlay = frame.copy()
    cv2.fillPoly(overlay, [pts], color)
    cv2.addWeighted(overlay, 0.14, frame, 0.86, 0, frame)
    cv2.polylines(frame, [pts], True, color, 2)
    origin = tuple(int(v) for v in pts[0])
    cv2.putText(frame, "DANGER ZONE", origin, cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return frame
