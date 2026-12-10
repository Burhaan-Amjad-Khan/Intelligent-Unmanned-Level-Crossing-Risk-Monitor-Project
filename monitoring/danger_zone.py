"""Danger-zone geometry: parsing, membership tests and rendering."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

MIN_ZONE_AREA = 0.01


@dataclass(frozen=True)
class ZoneHit:
    """Result of testing an object against the danger zone."""

    inside: bool
    point: tuple[int, int]


def polygon(zone, width: int, height: int) -> np.ndarray:
    return np.array([(int(x * width), int(y * height)) for x, y in zone], dtype=np.int32)


def area(points) -> float:
    total = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1], strict=True):
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


def parse_zone(text: str) -> list[tuple[float, float]]:
    """Parse ``x,y; x,y; ...`` normalized points, raising a readable ValueError."""
    if not text or not text.strip():
        raise ValueError(
            "A danger zone needs at least three points, e.g. 0.3,0.4; 0.7,0.4; 0.9,0.9; 0.1,0.9"
        )
    points: list[tuple[float, float]] = []
    for index, chunk in enumerate(text.replace("\n", ";").split(";"), start=1):
        chunk = chunk.strip()
        if not chunk:
            continue
        parts = [part for part in chunk.replace(" ", ",").split(",") if part]
        if len(parts) != 2:
            raise ValueError(f"Point {index} ('{chunk}') must be written as x,y.")
        try:
            x, y = (float(part) for part in parts)
        except ValueError:
            raise ValueError(f"Point {index} ('{chunk}') contains a non-numeric value.") from None
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise ValueError(f"Point {index} ({x:g}, {y:g}) is outside the frame; use values from 0 to 1.")
        points.append((round(x, 4), round(y, 4)))
    if len(points) < 3:
        raise ValueError("A danger zone needs at least three points.")
    if area(points) < MIN_ZONE_AREA:
        raise ValueError("Those points enclose almost no area; check the polygon order.")
    return points


def ground_point(bbox) -> tuple[int, int]:
    """Bottom-centre of a box: where the road user touches the ground."""
    x1, _y1, x2, y2 = bbox
    return int((x1 + x2) / 2), int(y2)


def contains(bbox, zone, width: int, height: int) -> ZoneHit:
    """True when the object's ground point falls inside the normalized polygon."""
    if width <= 0 or height <= 0:
        return ZoneHit(False, (0, 0))
    point = ground_point(bbox)
    zone_pts = polygon(zone, width, height)
    inside = cv2.pointPolygonTest(zone_pts, (float(point[0]), float(point[1])), False) >= 0
    return ZoneHit(bool(inside), point)


def draw_zone(frame: np.ndarray, zone, occupied: bool = False) -> np.ndarray:
    height, width = frame.shape[:2]
    pts = polygon(zone, width, height)
    colour = (86, 86, 250) if occupied else (60, 190, 240)
    overlay = frame.copy()
    cv2.fillPoly(overlay, [pts], colour)
    alpha = 0.10 if occupied else 0.05
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
    cv2.polylines(frame, [pts], True, colour, 2, cv2.LINE_AA)
    for point in pts:
        cv2.circle(frame, (int(point[0]), int(point[1])), 4, colour, -1, cv2.LINE_AA)
    label = "DANGER ZONE - OCCUPIED" if occupied else "DANGER ZONE"
    bottom = sorted((tuple(int(value) for value in point) for point in pts), key=lambda p: p[1])[-2:]
    anchor = max(bottom, key=lambda point: point[0])
    (text_width, text_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    cv2.putText(frame, label, (anchor[0] - text_width - 10, anchor[1] - text_height - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 2, cv2.LINE_AA)
    return frame


def zone_preview(zone, size=(520, 300)) -> np.ndarray:
    """Small BGR thumbnail of the polygon for the sidebar editor."""
    width, height = size
    canvas = np.full((height, width, 3), (24, 30, 36), np.uint8)
    for x in range(0, width, 26):
        cv2.line(canvas, (x, 0), (x, height), (34, 42, 50), 1)
    for y in range(0, height, 26):
        cv2.line(canvas, (0, y), (width, y), (34, 42, 50), 1)
    pts = polygon(zone, width, height)
    overlay = canvas.copy()
    cv2.fillPoly(overlay, [pts], (60, 180, 240))
    cv2.addWeighted(overlay, 0.22, canvas, 0.78, 0, canvas)
    cv2.polylines(canvas, [pts], True, (70, 200, 250), 2, cv2.LINE_AA)
    for x, y in pts:
        cv2.circle(canvas, (int(x), int(y)), 4, (235, 240, 245), -1, cv2.LINE_AA)
    cv2.putText(canvas, "DANGER ZONE", (10, height - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 170, 190), 1, cv2.LINE_AA)
    return canvas
