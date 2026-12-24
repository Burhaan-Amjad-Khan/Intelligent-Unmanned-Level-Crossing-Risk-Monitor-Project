"""Procedural railway-crossing scenes for hardware-free demonstrations.

Every frame is synthetic. It is tagged SIMULATED downstream and must never be
presented as real footage or as a real train-approach measurement.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

from detection.detector import Detection

CANVAS = (800, 450)
HORIZON = 0.268
RAIL_TOP, RAIL_BOTTOM = 0.330, 0.392


@dataclass(frozen=True)
class Actor:
    label: str
    lane: float  # -1 left shoulder … +1 right shoulder
    colour: tuple[int, int, int]
    spawn: float
    path: tuple[tuple[float, float], ...]  # (seconds after spawn, normalized ground y)


@dataclass(frozen=True)
class Scenario:
    title: str
    brief: str
    duration: float
    actors: tuple[Actor, ...]
    train: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class DemoFrame:
    frame: np.ndarray
    detections: tuple[Detection, ...]
    approach: bool
    level: float
    elapsed: float
    scenario: str


SCENARIOS: dict[str, Scenario] = {
    "Passing traffic": Scenario(
        title="Passing traffic",
        brief="Two cars cross quickly and clear the zone; a pedestrian walks along the shoulder.",
        duration=18.0,
        actors=(
            Actor("car", -0.45, (138, 102, 62), 0.6, ((0, 1.06), (8.0, 0.26))),
            Actor("car", 0.46, (88, 94, 104), 4.8, ((0, 1.06), (8.5, 0.24))),
            Actor("person", -1.05, (128, 108, 84), 2.0, ((0, 1.02), (14.0, 0.52))),
        ),
    ),
    "Vehicle stalls on the crossing": Scenario(
        title="Vehicle stalls on the crossing",
        brief="A car stops between the rails; dwell time escalates the risk level.",
        duration=30.0,
        actors=(
            Actor("car", 0.22, (58, 62, 122), 0.8, ((0, 1.06), (4.0, 0.70), (21.0, 0.70), (25.0, 0.28))),
            Actor("person", 1.06, (128, 106, 82), 6.0, ((0, 1.02), (18.0, 0.55))),
        ),
    ),
    "Pedestrian on the crossing": Scenario(
        title="Pedestrian on the crossing",
        brief="A pedestrian walks onto the crossing and lingers — a vulnerable road user in the zone.",
        duration=24.0,
        actors=(
            Actor("person", 0.04, (138, 114, 90), 1.0, ((0, 1.05), (9.0, 0.66), (17.0, 0.66), (21.5, 0.34))),
            Actor("car", -0.52, (138, 102, 62), 13.0, ((0, 1.06), (7.0, 0.24))),
        ),
    ),
    "Simulated train approach": Scenario(
        title="Simulated train approach (clear crossing)",
        brief="SIMULATED train approach with an empty crossing: the approach alone raises CAUTION.",
        duration=20.0,
        actors=(
            Actor("car", -0.5, (88, 94, 104), 0.2, ((0, 1.06), (4.2, 0.24))),
            Actor("person", 1.04, (132, 108, 84), 1.0, ((0, 1.02), (16.0, 0.50))),
        ),
        train=((0.0, 0.0), (4.0, 0.0), (9.0, 1.0), (14.0, 1.0), (18.0, 0.0)),
    ),
    "Train approach + blocked crossing": Scenario(
        title="Train approach with a blocked crossing",
        brief="SIMULATED train approach while vehicles are stalled inside the danger zone — HIGH RISK.",
        duration=26.0,
        actors=(
            Actor("car", 0.16, (58, 62, 122), 0.6, ((0, 1.06), (4.0, 0.68), (26.0, 0.68))),
            Actor("truck", -0.34, (108, 112, 118), 3.0, ((0, 1.06), (6.5, 0.84), (26.0, 0.84))),
        ),
        train=((0.0, 0.0), (6.0, 0.0), (11.0, 1.0), (19.0, 1.0), (24.0, 0.0)),
    ),
    "Crossing clears after an alert": Scenario(
        title="Crossing clears after an alert",
        brief="A blocked crossing with a SIMULATED approach recovers to CAUTION and then SAFE.",
        duration=26.0,
        actors=(
            Actor("car", 0.20, (138, 102, 62), 0.6, ((0, 1.06), (3.0, 0.68), (9.0, 0.68), (13.0, 0.24))),
            Actor("person", -1.02, (136, 112, 88), 2.0, ((0, 1.02), (14.0, 0.50))),
        ),
        train=((0.0, 0.0), (1.0, 0.0), (5.0, 1.0), (10.0, 1.0), (14.0, 0.0)),
    ),
}


def _blend(first, second, ratio: float):
    return tuple(int(round(first[i] + (second[i] - first[i]) * ratio)) for i in range(3))


def _sample(keys, moment: float) -> float:
    if not keys:
        return 0.0
    if moment <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:], strict=True):
        if moment <= t1:
            span = t1 - t0
            return v0 + (v1 - v0) * ((moment - t0) / span if span > 0 else 1.0)
    return keys[-1][1]


def _actor_y(actor: Actor, moment: float) -> float | None:
    if moment < actor.spawn:
        return None
    local = moment - actor.spawn
    if local > actor.path[-1][0]:
        return None
    return _sample(actor.path, local)


def _build_background(width: int, height: int) -> np.ndarray:
    horizon = int(HORIZON * height)
    image = np.zeros((height, width, 3), np.uint8)
    for y in range(height):
        if y < horizon:
            image[y, :] = _blend((108, 116, 128), (188, 194, 200), y / max(1, horizon - 1))
        else:
            image[y, :] = _blend((108, 118, 100), (72, 80, 70),
                                 (y - horizon) / max(1, height - horizon - 1))

    cv2.rectangle(image, (0, horizon - 18), (width, horizon + 2), (72, 86, 74), -1)
    for x in range(-20, width, 88):
        cv2.circle(image, (x + 22, horizon - 16), 22, (64, 80, 68), -1, cv2.LINE_AA)
        cv2.circle(image, (x + 62, horizon - 26), 15, (68, 84, 72), -1, cv2.LINE_AA)

    shoulder = np.array([(int(0.44 * width), horizon), (int(0.56 * width), horizon),
                         (width, height), (0, height)], np.int32)
    cv2.fillPoly(image, [shoulder], (110, 112, 114))
    road = np.array([(int(0.468 * width), horizon + 2), (int(0.532 * width), horizon + 2),
                     (int(0.895 * width), height), (int(0.105 * width), height)], np.int32)
    cv2.fillPoly(image, [road], (64, 66, 72))
    cv2.polylines(image, [np.array([(int(0.468 * width), horizon + 2), (int(0.105 * width), height)], np.int32)],
                  False, (222, 220, 206), 4, cv2.LINE_AA)
    cv2.polylines(image, [np.array([(int(0.532 * width), horizon + 2), (int(0.895 * width), height)], np.int32)],
                  False, (222, 220, 206), 4, cv2.LINE_AA)
    for index in range(9):
        y0 = int(horizon + (height - horizon) * (index / 9) ** 1.6)
        y1 = int(horizon + (height - horizon) * ((index + 0.55) / 9) ** 1.6)
        thickness = max(1, int(2 + 6 * (y0 - horizon) / max(1, height - horizon)))
        cv2.line(image, (width // 2, y0), (width // 2, y1), (214, 212, 198), thickness, cv2.LINE_AA)

    top, bottom = int(RAIL_TOP * height), int(RAIL_BOTTOM * height)
    cv2.rectangle(image, (0, top - 7), (width, bottom + 7), (122, 122, 120), -1)
    for x in range(-12, width, 30):
        cv2.rectangle(image, (x, top - 2), (x + 16, bottom + 2), (72, 66, 60), -1)
    deck = np.array([(int(0.462 * width), top), (int(0.538 * width), top),
                     (int(0.578 * width), bottom), (int(0.422 * width), bottom)], np.int32)
    cv2.fillPoly(image, [deck], (62, 64, 68))
    cv2.polylines(image, [deck], True, (228, 224, 208), 2, cv2.LINE_AA)
    for y in (top + 2, bottom - 10):
        cv2.line(image, (0, y), (width, y), (178, 180, 184), 5, cv2.LINE_AA)
        cv2.line(image, (0, y + 3), (width, y + 3), (118, 120, 124), 2, cv2.LINE_AA)

    # raised barrier arm on the right shoulder and a crossbuck on the left
    post_x = int(0.655 * width)
    cv2.rectangle(image, (post_x - 4, top - 10), (post_x + 4, bottom + 46), (74, 78, 84), -1)
    arm_start = (post_x, top - 12)
    arm_end = (post_x - int(0.085 * width), top - 92)
    for index in range(6):
        t0, t1 = index / 6, (index + 1) / 6
        p0 = (int(arm_start[0] + (arm_end[0] - arm_start[0]) * t0),
              int(arm_start[1] + (arm_end[1] - arm_start[1]) * t0))
        p1 = (int(arm_start[0] + (arm_end[0] - arm_start[0]) * t1),
              int(arm_start[1] + (arm_end[1] - arm_start[1]) * t1))
        cv2.line(image, p0, p1, (46, 46, 200) if index % 2 == 0 else (234, 234, 234),
                 7, cv2.LINE_AA)

    sign_x, sign_y = int(0.175 * width), top - 62
    cv2.line(image, (sign_x, bottom + 40), (sign_x, sign_y + 20), (70, 74, 80), 5, cv2.LINE_AA)
    cv2.line(image, (sign_x - 22, sign_y - 22), (sign_x + 22, sign_y + 22), (236, 236, 236),
             6, cv2.LINE_AA)
    cv2.line(image, (sign_x - 22, sign_y + 22), (sign_x + 22, sign_y - 22), (236, 236, 236),
             6, cv2.LINE_AA)

    cv2.putText(image, "STOP", (int(0.46 * width), int(0.62 * height)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (198, 200, 204), 3, cv2.LINE_AA)

    post_x = int(0.855 * width)
    cv2.line(image, (post_x, bottom + 100), (post_x, top - 44), (58, 60, 64), 9, cv2.LINE_AA)
    cv2.rectangle(image, (post_x - 24, top - 96), (post_x + 24, top - 40), (40, 42, 46), -1, cv2.LINE_AA)
    cv2.rectangle(image, (post_x - 30, top - 102), (post_x + 30, top - 96), (232, 230, 220), -1, cv2.LINE_AA)

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    radius = np.sqrt(((xx - width / 2) / (width / 2)) ** 2 + ((yy - height / 2) / (height / 2)) ** 2)
    vignette = np.clip(1.0 - 0.26 * np.clip(radius - 0.35, 0, None), 0, 1)[..., None]
    graded = np.clip(image.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

    # camera-like grade: slightly muted colour plus fine sensor grain
    grey = cv2.cvtColor(graded, cv2.COLOR_BGR2GRAY)
    muted = cv2.addWeighted(graded, 0.84, cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR), 0.16, 0)
    grain = np.random.default_rng(7).normal(0.0, 3.4, (height, width, 1)).astype(np.float32)
    return np.clip(muted.astype(np.float32) + grain, 0, 255).astype(np.uint8)


def _car(image, cx, feet, scale, colour):
    width, height = max(18, int(100 * scale)), max(16, int(78 * scale))
    x1, y1 = cx - width // 2, feet - height
    edge = tuple(int(value * 0.42) for value in colour)
    cv2.ellipse(image, (cx, feet), (width // 2 + 4, max(2, int(6 * scale))),
                0, 0, 360, (40, 44, 44), -1, cv2.LINE_AA)
    tyre_w, tyre_h = max(4, int(width * 0.15)), max(5, int(height * 0.24))
    for wheel_x in (x1 + int(width * 0.03), x1 + width - int(width * 0.03) - tyre_w):
        cv2.rectangle(image, (wheel_x, feet - tyre_h), (wheel_x + tyre_w, feet), (28, 30, 32), -1)
    body_top = y1 + int(height * 0.40)
    cv2.rectangle(image, (x1, body_top), (x1 + width, feet - int(height * 0.12)),
                  colour, -1, cv2.LINE_AA)
    # Pseudo-3D shading: lit roof edge above, darker rocker panel below, so the body
    # reads as a volume rather than a flat sticker.
    highlight = tuple(min(255, int(value * 1.45 + 14)) for value in colour)
    shade = tuple(int(value * 0.62) for value in colour)
    band_h = max(1, int(height * 0.06))
    cv2.rectangle(image, (x1, body_top), (x1 + width, body_top + band_h), highlight, -1, cv2.LINE_AA)
    cv2.rectangle(image, (x1, feet - int(height * 0.12) - band_h),
                  (x1 + width, feet - int(height * 0.12)), shade, -1, cv2.LINE_AA)
    cabin = np.array([(x1 + int(width * 0.20), body_top + 2),
                      (x1 + int(width * 0.31), y1),
                      (x1 + int(width * 0.69), y1),
                      (x1 + int(width * 0.80), body_top + 2)], np.int32)
    cv2.fillPoly(image, [cabin], colour, cv2.LINE_AA)
    cv2.polylines(image, [cabin], True, edge, max(1, int(1.4 * scale)), cv2.LINE_AA)
    window = np.array([(x1 + int(width * 0.25), body_top - 1),
                       (x1 + int(width * 0.34), y1 + int(height * 0.07)),
                       (x1 + int(width * 0.66), y1 + int(height * 0.07)),
                       (x1 + int(width * 0.75), body_top - 1)], np.int32)
    cv2.fillPoly(image, [window], (44, 48, 56), cv2.LINE_AA)
    cv2.rectangle(image, (x1, feet - int(height * 0.17)), (x1 + width, feet - int(height * 0.12)),
                  edge, -1)
    light_top = body_top + int(height * 0.06)
    light_bottom = light_top + max(3, int(height * 0.10))
    cv2.rectangle(image, (x1 + int(width * 0.04), light_top),
                  (x1 + int(width * 0.20), light_bottom), (52, 60, 205), -1, cv2.LINE_AA)
    cv2.rectangle(image, (x1 + int(width * 0.80), light_top),
                  (x1 + int(width * 0.96), light_bottom), (52, 60, 205), -1, cv2.LINE_AA)
    cv2.rectangle(image, (cx - int(width * 0.11), light_top),
                  (cx + int(width * 0.11), light_bottom), (206, 208, 210), -1, cv2.LINE_AA)
    return (x1, y1, x1 + width, feet)


def _person(image, cx, feet, scale, colour):
    height, width = max(18, int(62 * scale)), max(7, int(20 * scale))
    head_radius = max(3, int(7 * scale))
    cv2.ellipse(image, (cx, feet), (width // 2 + 3, max(2, int(5 * scale))),
                0, 0, 360, (46, 50, 50), -1, cv2.LINE_AA)
    body_top = feet - height
    cv2.circle(image, (cx, body_top + head_radius), head_radius, (150, 170, 196), -1, cv2.LINE_AA)
    torso_top = body_top + head_radius * 2 + 2
    cv2.rectangle(image, (cx - width // 2, torso_top), (cx + width // 2, feet - int(height * 0.34)),
                  colour, -1, cv2.LINE_AA)
    leg = max(2, int(3 * scale))
    cv2.line(image, (cx - int(width * 0.18), feet - int(height * 0.34)),
             (cx - int(width * 0.34), feet), (38, 42, 52), leg, cv2.LINE_AA)
    cv2.line(image, (cx + int(width * 0.18), feet - int(height * 0.34)),
             (cx + int(width * 0.34), feet), (38, 42, 52), leg, cv2.LINE_AA)
    arm = max(2, int(2.5 * scale))
    shoulder = torso_top + int(height * 0.10)
    cv2.line(image, (cx - width // 2, shoulder), (cx - int(width * 0.95), shoulder + int(height * 0.18)),
             colour, arm, cv2.LINE_AA)
    cv2.line(image, (cx + width // 2, shoulder), (cx + int(width * 0.95), shoulder + int(height * 0.18)),
             colour, arm, cv2.LINE_AA)
    return (cx - width // 2, body_top, cx + width // 2, feet)


def _bicycle(image, cx, feet, scale, colour):
    radius = max(4, int(10 * scale))
    thickness = max(2, int(2 * scale))
    cv2.circle(image, (cx - radius, feet - radius), radius, (40, 44, 52), thickness, cv2.LINE_AA)
    cv2.circle(image, (cx + radius, feet - radius), radius, (40, 44, 52), thickness, cv2.LINE_AA)
    cv2.line(image, (cx - radius, feet - radius), (cx, feet - radius * 3), colour, thickness, cv2.LINE_AA)
    cv2.line(image, (cx, feet - radius * 3), (cx + radius, feet - radius), colour, thickness, cv2.LINE_AA)
    cv2.circle(image, (cx, feet - radius * 4), max(3, int(6 * scale)), (150, 170, 196), -1, cv2.LINE_AA)
    return (cx - radius - 2, feet - radius * 5, cx + radius + 2, feet)


def _draw_actor(image, actor: Actor, ground_y: float, size):
    width, height = size
    spread = 0.42 * (0.22 + 0.78 * ground_y)
    cx = int((0.5 + actor.lane * spread) * width)
    feet = int(ground_y * height)
    scale = 0.34 + 0.72 * ground_y
    if actor.label == "person":
        return _person(image, cx, feet, scale, actor.colour)
    if actor.label in {"bicycle", "motorcycle"}:
        return _bicycle(image, cx, feet, scale, actor.colour)
    if actor.label == "truck":
        return _car(image, cx, feet, scale * 1.25, actor.colour)
    return _car(image, cx, feet, scale, actor.colour)


def _draw_train(image, level: float, size) -> None:
    if level <= 0.03:
        return
    width, height = size
    front = int((1.30 - 0.92 * level) * width)
    coach = int((1.5 + 0.9 * level) * width)
    body_height = int(52 + 76 * level)
    bottom = int(RAIL_BOTTOM * height) + 2 + int(8 * level)
    top = bottom - body_height
    x1, x2 = front - coach, front
    cv2.rectangle(image, (x1, top), (x2, bottom), (92, 56, 36), -1, cv2.LINE_AA)
    # Metallic body: bright roof band, warm mid band, dark skirt — reads as a volume.
    cv2.rectangle(image, (x1, top), (x2, top + max(4, int(body_height * 0.14))), (146, 102, 66), -1)
    cv2.rectangle(image, (x1, top + int(body_height * 0.42)),
                  (x2, top + int(body_height * 0.48)), (128, 122, 108), -1)
    cv2.rectangle(image, (x1, bottom - max(4, int(body_height * 0.10))), (x2, bottom),
                  (30, 30, 32), -1)
    for window_x in range(max(x1, 0), x2, 40):
        cv2.rectangle(image, (window_x + 6, top + int(body_height * 0.22)),
                      (window_x + 32, top + int(body_height * 0.60)), (58, 50, 42), -1)
    cv2.rectangle(image, (x2 - int(body_height * 0.50), top + int(body_height * 0.16)),
                  (x2 - 6, top + int(body_height * 0.62)), (28, 32, 40), -1)
    headlight = (x2 - 5, bottom - int(body_height * 0.30))
    cv2.circle(image, headlight, 5, (240, 246, 255), -1, cv2.LINE_AA)
    cv2.circle(image, headlight, int(12 + 18 * level), (120, 200, 255), 2, cv2.LINE_AA)
    cv2.line(image, (x1, top), (x2, top), (158, 112, 72), 2, cv2.LINE_AA)
    # Motion streaks while the train is sweeping through the frame.
    moving = 0.04 < level < 0.96
    if moving:
        streak_y = top + int(body_height * 0.5)
        for offset in (18, 34, 52):
            x_s = max(0, x1 - offset)
            cv2.line(image, (x_s, streak_y - offset // 2), (x1, streak_y - offset // 2),
                     (110, 96, 80), max(1, int(2 * level + 1)), cv2.LINE_AA)


def _draw_signal(image, level: float, size, moment: float) -> None:
    width, height = size
    x = int(0.855 * width)
    y = int(RAIL_TOP * height) - 68
    blinking = level > 0.02 and int(moment * 2.6) % 2 == 0
    for offset in (-11, 11):
        colour = (60, 60, 230) if blinking else (40, 44, 52)
        cv2.circle(image, (x + offset, y), 7, colour, -1, cv2.LINE_AA)
        if blinking:
            cv2.circle(image, (x + offset, y), 13, (60, 60, 230), 1, cv2.LINE_AA)


class DemoFeed:
    """Deterministic synthetic crossing feed. Never real footage."""

    def __init__(self, scenario_name: str, size=CANVAS):
        if scenario_name not in SCENARIOS:
            raise ValueError(f"Unknown demonstration scenario '{scenario_name}'.")
        self.name = scenario_name
        self.scenario = SCENARIOS[scenario_name]
        self.size = size
        self.background = _build_background(*size)
        self.started = time.monotonic()

    @property
    def description(self) -> str:
        return f"Demo scene · {self.name} (simulated)"

    def reset(self) -> None:
        self.started = time.monotonic()

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def step(self) -> DemoFrame:
        return self.frame_at(self.elapsed() % self.scenario.duration)

    def frame_at(self, moment: float) -> DemoFrame:
        image = self.background.copy()
        level = _sample(self.scenario.train, moment) if self.scenario.train else 0.0
        _draw_train(image, level, self.size)

        visible = []
        for actor in self.scenario.actors:
            ground_y = _actor_y(actor, moment)
            if ground_y is not None:
                visible.append((ground_y, actor))

        detections = []
        for ground_y, actor in sorted(visible, key=lambda item: item[0]):
            bbox = _draw_actor(image, actor, ground_y, self.size)
            confidence = round(0.82 + 0.1 * math.sin(1.7 * moment + len(actor.label)), 3)
            detections.append(Detection(actor.label, confidence, bbox, "SIMULATED"))

        _draw_signal(image, level, self.size, moment)

        # Photographic depth of field: the far band (horizon to mid-frame) is softly
        # blurred, so distant actors read as distant instead of cardboard cut-outs.
        width, height = self.size
        blur_top, blur_bottom = int(HORIZON * height) + 8, int(0.48 * height)
        if blur_bottom > blur_top + 8:
            band = image[blur_top:blur_bottom]
            image[blur_top:blur_bottom] = cv2.addWeighted(
                cv2.GaussianBlur(band, (0, 0), 2.2), 0.62, band, 0.38, 0)
        return DemoFrame(image, tuple(detections), level > 0.05, level, moment, self.name)
