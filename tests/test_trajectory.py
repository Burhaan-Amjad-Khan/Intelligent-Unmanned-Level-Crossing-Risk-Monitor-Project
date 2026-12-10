"""Motion estimation and time-to-zone prediction must be explainable and safe."""

import numpy as np
import pytest

from detection.trajectory import predict_zone_entry, velocity_from_history

# A zone rectangle on the right half of a 640x480 frame.
ZONE = np.array([(320, 0), (640, 0), (640, 480), (320, 480)], dtype=np.int32)


def moving_history(x0=60.0, y0=400.0, vx=60.0, vy=0.0, start=10.0, step=0.5, count=8):
    return [(start + index * step, (x0 + vx * index * step, y0 + vy * index * step))
            for index in range(count)]


def test_velocity_fit_recovers_constant_speed():
    vx, vy, speed = velocity_from_history(moving_history(vx=60, vy=20))
    assert vx == pytest.approx(60.0, abs=1.0)
    assert vy == pytest.approx(20.0, abs=1.0)
    assert speed == pytest.approx(np.hypot(60, 20), abs=1.5)


def test_too_few_samples_are_rejected():
    with pytest.raises(ValueError):
        velocity_from_history(moving_history(count=2))


def test_stationary_history_yields_zero_velocity():
    vx, vy, speed = velocity_from_history([(t, (100, 100)) for t in (0.0, 0.5, 1.0, 1.5)])
    assert (vx, vy, speed) == (0.0, 0.0, 0.0)


def test_history_spanning_too_little_time_is_rejected():
    with pytest.raises(ValueError):
        velocity_from_history([(t, (100 + t, 400)) for t in (0.0, 0.1, 0.2)])


def test_object_moving_towards_the_zone_gets_an_eta():
    # Ground point runs 60 px/s rightwards from x=60; the zone starts at x=320.
    # Last sample lands at t=13.5 (x=270); 0.1 s later the fit projects from x=276.
    hit = predict_zone_entry(moving_history(vx=60), ZONE, now=13.6,
                             horizon=5.0, min_speed=1.0)
    assert hit is not None
    assert hit.eta == pytest.approx((320 - 276) / 60, abs=0.25)
    assert hit.point[0] >= 320


def test_object_moving_away_gets_no_eta():
    leftwards = moving_history(vx=-60)
    assert predict_zone_entry(leftwards, ZONE, now=13.6, horizon=5.0, min_speed=1.0) is None


def test_slow_drift_is_ignored():
    drifting = moving_history(vx=0.5)
    assert predict_zone_entry(drifting, ZONE, now=13.6, horizon=5.0, min_speed=1.0) is None


def test_object_already_inside_gets_no_eta():
    inside = moving_history(x0=400.0, vx=60)
    assert predict_zone_entry(inside, ZONE, now=13.6, horizon=5.0, min_speed=1.0) is None


def test_short_horizon_cuts_off_far_predictions():
    fast = moving_history(x0=0.0, vx=30)  # ~10.7 s to reach the zone
    assert predict_zone_entry(fast, ZONE, now=13.6, horizon=5.0, min_speed=1.0) is None
    hit = predict_zone_entry(fast, ZONE, now=13.6, horizon=15.0, min_speed=1.0)
    assert hit is not None


def test_stale_history_decays_into_no_prediction():
    # Velocity was high, but the object has not been seen for 8 s: prediction is dropped.
    stale = moving_history(vx=60)
    assert predict_zone_entry(stale, ZONE, now=23.0, horizon=5.0, min_speed=1.0) is None


def test_invalid_polygon_is_ignored():
    assert predict_zone_entry(moving_history(vx=60), np.array([(0, 0)]), now=13.6,
                              horizon=5.0, min_speed=1.0) is None
