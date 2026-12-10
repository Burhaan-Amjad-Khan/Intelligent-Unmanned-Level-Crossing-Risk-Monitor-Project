"""The analysis pipeline: detections, tracking, zone logic, risk and annotation."""

from __future__ import annotations

import time
from dataclasses import dataclass

import cv2
import numpy as np

from config.settings import (
    MIN_APPROACH_SPEED_RATIO,
    PREDICTION_HORIZON_SECONDS,
)
from detection.object_tracker import IouTracker
from detection.trajectory import predict_zone_entry
from monitoring.danger_zone import contains, draw_zone, polygon
from risk_engine.risk_calculator import RiskAssessment, RiskCalculator

STATE_COLOURS = {"SAFE": (140, 220, 100), "CAUTION": (80, 200, 245), "HIGH RISK": (90, 90, 250)}
BOX_COLOUR_INSIDE = (80, 80, 250)
BOX_COLOUR_OUTSIDE = (130, 215, 140)
APPROACH_COLOUR = (60, 170, 250)  # amber arrow + ETA for objects closing on the zone


@dataclass
class FrameResult:
    frame: np.ndarray | None
    objects: list[dict]
    transitions: list[dict]
    assessment: RiskAssessment
    approach: bool = False


class VideoProcessor:
    def __init__(self, detector=None, tracker: IouTracker | None = None,
                 calculator: RiskCalculator | None = None):
        self.detector = detector
        self.tracker = tracker or IouTracker()
        self.calculator = calculator or RiskCalculator()

    def process(self, frame, zone, *, confidence: float = 0.35, detections=None,
                approach: bool = False, approach_source: str = "NO TRAIN FEED",
                source_label: str = "LIVE YOLO", now: float | None = None) -> FrameResult:
        now = float(now if now is not None else time.monotonic())
        if frame is None or getattr(frame, "size", 0) == 0:
            return FrameResult(None, [], [], self.calculator.assess([], approach, approach_source),
                               approach)

        height, width = frame.shape[:2]
        if detections is None:
            detections = self.detector.detect(frame, confidence) if self.detector else []
        detections = [det for det in detections if det.confidence >= confidence]

        objects: list[dict] = []
        transitions: list[dict] = []
        zone_px = polygon(zone, width, height)
        for track in self.tracker.update(detections, now):
            hit = contains(track.bbox, zone, width, height)
            if hit.inside and not track.in_zone:
                track.in_zone, track.zone_since = True, now
                transitions.append({"kind": "ZONE_ENTRY", "track_id": track.track_id,
                                    "label": track.label, "dwell": 0.0})
            elif not hit.inside and track.in_zone:
                transitions.append({"kind": "ZONE_EXIT", "track_id": track.track_id,
                                    "label": track.label, "dwell": round(track.dwell(now), 1)})
                track.in_zone, track.zone_since = False, None
            approach_hit = None
            if not track.in_zone:
                approach_hit = predict_zone_entry(
                    track.ground_history, zone_px, now=now,
                    horizon=PREDICTION_HORIZON_SECONDS,
                    min_speed=MIN_APPROACH_SPEED_RATIO * height,
                )
            ground_x, ground_y = track.bbox[0] + (track.bbox[2] - track.bbox[0]) / 2, track.bbox[3]
            # Recent ground path (normalized 0..1): feeds the motion trails in the 3D twin.
            trail = [
                (round(px / max(1, width), 4), round(py / max(1, height), 4))
                for _t, (px, py) in list(track.ground_history)[-6:]
            ]
            entry = approach_hit.point if approach_hit else None
            objects.append({
                "track_id": track.track_id,
                "label": track.label,
                "confidence": round(track.confidence, 3),
                "bbox": track.bbox,
                # Normalized ground contact point (0..1) feeds the 3D zone twin.
                "ground": (round(ground_x / max(1, width), 4),
                           round(ground_y / max(1, height), 4)),
                "trail": trail,
                "in_zone": track.in_zone,
                "dwell": round(track.dwell(now), 1),
                "approaching": approach_hit is not None,
                "eta": approach_hit.eta if approach_hit else None,
                "entry_point": entry,
                # Normalized forecast entry point, for the 3D approach rays.
                "entry_norm": ((round(entry[0] / max(1, width), 4),
                                round(entry[1] / max(1, height), 4)) if entry else None),
                "source": "SIMULATED" if "SIMULATED" in source_label else "REAL_YOLO",
            })

        objects.sort(key=lambda item: (not item["in_zone"], item["track_id"]))
        assessment = self.calculator.assess(objects, approach, approach_source)
        annotated = self._annotate(frame.copy(), zone, objects, assessment,
                                   approach, approach_source, source_label)
        return FrameResult(annotated, objects, transitions, assessment, approach)

    @staticmethod
    def _annotate(frame, zone, objects, assessment, approach, approach_source, source_label):
        height, width = frame.shape[:2]
        draw_zone(frame, zone, occupied=any(obj["in_zone"] for obj in objects))

        for obj in objects:
            x1, y1, x2, y2 = obj["bbox"]
            colour = BOX_COLOUR_INSIDE if obj["in_zone"] else BOX_COLOUR_OUTSIDE
            cv2.rectangle(frame, (x1, y1), (x2, y2), colour, 2, cv2.LINE_AA)
            label = f"#{obj['track_id']} {obj['label']} {obj['confidence']:.0%}"
            if obj["in_zone"] and obj["dwell"] >= 0.5:
                label += f"  {obj['dwell']:.1f}s"
            (text_width, text_height), _ = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            top = max(0, y1 - text_height - 8)
            cv2.rectangle(frame, (x1, top), (x1 + text_width + 10, top + text_height + 7), colour, -1)
            cv2.putText(frame, label, (x1 + 5, top + text_height + 2),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (16, 20, 24), 1, cv2.LINE_AA)

            if obj.get("approaching") and obj.get("eta") is not None \
                    and obj.get("entry_point") is not None:
                eta = obj["eta"]
                entry_x, entry_y = obj["entry_point"]
                entry_x = min(max(0, int(entry_x)), width - 1)
                entry_y = min(max(0, int(entry_y)), height - 1)
                cv2.arrowedLine(frame, (int((x1 + x2) / 2), int(y2)),
                                (entry_x, entry_y), APPROACH_COLOUR, 2,
                                cv2.LINE_AA, tipLength=0.12)
                eta_text = f"ETA {eta:.1f}s"
                cv2.putText(frame, eta_text, (int((x1 + x2) / 2) + 8, int(y2) - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, APPROACH_COLOUR, 1, cv2.LINE_AA)

        bar = frame.copy()
        cv2.rectangle(bar, (0, 0), (width, 44), (12, 16, 22), -1)
        cv2.addWeighted(bar, 0.72, frame, 0.28, 0, frame)
        colour = STATE_COLOURS[assessment.state]
        cv2.circle(frame, (22, 23), 7, colour, -1, cv2.LINE_AA)
        cv2.putText(frame, source_label, (38, 28), cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (210, 220, 232), 1, cv2.LINE_AA)
        state_text = f"{assessment.state}  {assessment.score}/100"
        (state_width, _), _ = cv2.getTextSize(state_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        cv2.putText(frame, state_text, (max(160, width - state_width - 16), 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2, cv2.LINE_AA)

        if approach:
            strip = frame.copy()
            cv2.rectangle(strip, (0, 44), (width, 74), (32, 24, 18), -1)
            cv2.addWeighted(strip, 0.7, frame, 0.3, 0, frame)
            cv2.putText(frame, f"TRAIN APPROACH - {approach_source}", (12, 66),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (80, 180, 250), 1, cv2.LINE_AA)

        if "SIMULATED" in source_label:
            cv2.putText(frame, "SIMULATED SCENE - NOT REAL FOOTAGE", (12, height - 14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 190, 235), 1, cv2.LINE_AA)
        return frame
