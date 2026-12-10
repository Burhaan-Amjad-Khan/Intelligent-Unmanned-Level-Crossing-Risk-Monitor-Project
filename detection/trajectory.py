"""Motion estimation and time-to-zone prediction.

A road user that is *heading towards* the danger zone is riskier than one parked
far away from it, but plain occupancy checks only fire once the object is already
inside. This module closes that gap: it fits a velocity to the recent ground-point
history of a track, projects the path forward and reports the earliest moment the
projected ground point would cross into the zone polygon (an ETA), or ``None``
when the object is stationary, drifting, moving away, or already inside.

Layering note: this module lives under ``detection`` and never imports from
``monitoring``; the caller converts the normalized zone to pixel coordinates.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

# Prediction inputs that produced stable, explainable ETAs during testing.
MIN_HISTORY_POINTS = 3      # fewer samples cannot support a trustworthy velocity
MIN_HISTORY_SPAN = 0.40     # seconds of history needed before fitting a velocity
PROJECTION_STEP = 0.20      # seconds between projected probe points
MAX_HISTORY_POINTS = 12     # ring-buffer size kept per track


@dataclass(frozen=True)
class Approach:
    """A predicted future entry into the danger zone."""

    eta: float                    # seconds from ``now`` until projected entry
    point: tuple[float, float]    # projected entry ground point, pixels
    speed: float                  # ground-point speed in px/s


def ground_point_of(bbox) -> tuple[int, int]:
    """Bottom-centre of a box: where the road user touches the ground."""
    x1, _y1, x2, y2 = bbox
    return int((x1 + x2) / 2), int(y2)


def velocity_from_history(history) -> tuple[float, float, float]:
    """Least-squares velocity (vx, vy, speed) from ``(t, (x, y))`` samples.

    A stationary object yields (0, 0, 0); raising is reserved for histories
    that cannot support any fit at all.
    """
    samples = list(history)[-MAX_HISTORY_POINTS:]
    if len(samples) < MIN_HISTORY_POINTS:
        raise ValueError("not enough history samples")
    times = np.array([float(t) for t, _ in samples], dtype=np.float64)
    xs = np.array([float(p[0]) for _, p in samples], dtype=np.float64)
    ys = np.array([float(p[1]) for _, p in samples], dtype=np.float64)
    span = float(times[-1] - times[0])
    if span < MIN_HISTORY_SPAN:
        raise ValueError("history span too short")
    times -= times[0]
    variance = float(np.var(times))
    if variance <= 1e-9:
        raise ValueError("degenerate time axis")
    vx = float(np.cov(times, xs, bias=True)[0, 1] / variance)
    vy = float(np.cov(times, ys, bias=True)[0, 1] / variance)
    return vx, vy, float(np.hypot(vx, vy))


def predict_zone_entry(history, zone_polygon_px, *, now: float, horizon: float,
                       min_speed: float) -> Approach | None:
    """Earliest projected zone crossing within ``horizon`` seconds, or ``None``.

    ``history`` is the track's ``(timestamp, ground_point)`` samples;
    ``zone_polygon_px`` is an ``np.int32`` array of pixel coordinates.
    """
    polygon = np.asarray(zone_polygon_px, dtype=np.int32)
    if polygon.ndim != 2 or polygon.shape[0] < 3:
        return None
    samples = list(history)[-MAX_HISTORY_POINTS:]
    try:
        vx, vy, speed = velocity_from_history(samples)
    except ValueError:
        return None

    last_time, last_point = samples[-1]
    age = max(0.0, float(now) - float(last_time))
    origin = (float(last_point[0]) + vx * age, float(last_point[1]) + vy * age)
    # Speed decays the longer the object has been unseen, so stale tracks do not
    # keep predicting from a stale course.
    decay = 0.5 ** (age / 1.0)
    effective_speed = speed * decay
    if effective_speed < min_speed:
        return None

    if cv2.pointPolygonTest(polygon, (float(origin[0]), float(origin[1])), False) >= 0:
        return None  # already inside; occupancy logic owns this object

    vx_d, vy_d = vx * decay, vy * decay
    steps = max(1, int(horizon / PROJECTION_STEP))
    for index in range(1, steps + 1):
        t = index * PROJECTION_STEP
        px = origin[0] + vx_d * t
        py = origin[1] + vy_d * t
        if cv2.pointPolygonTest(polygon, (float(px), float(py)), False) >= 0:
            return Approach(eta=round(float(t), 2),
                            point=(round(float(px), 1), round(float(py), 1)),
                            speed=round(effective_speed, 1))
    return None
