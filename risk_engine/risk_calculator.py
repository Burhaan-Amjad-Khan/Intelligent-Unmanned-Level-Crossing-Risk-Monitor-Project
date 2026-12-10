"""Transparent rule-based risk scoring (attention priority, not accident probability)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from config.settings import (
    APPROACHING_BASE_SCORE,
    APPROACHING_MAX_OBJECTS,
    APPROACHING_PER_EXTRA,
    CAUTION_SCORE,
    HIGH_RISK_SCORE,
    VULNERABLE_CLASSES,
)

LEVELS = {"SAFE": 0, "CAUTION": 1, "HIGH RISK": 2}


@dataclass(frozen=True)
class RiskAssessment:
    state: str
    score: int
    reason: str
    factors: tuple[str, ...] = ()
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def level(self) -> int:
        return LEVELS.get(self.state, 0)


class RiskCalculator:
    """Scores zone occupancy, dwell time, approaching motion and train-approach input.

    Weights: approach 35, occupancy 45-55, sustained dwell up to 30,
    vulnerable road user 5, objects moving towards the zone 10-25,
    simultaneous approach + occupancy 10. Capped at 100.
    """

    def assess(self, objects=(), approach: bool = False,
               approach_source: str = "NO TRAIN FEED", now: datetime | None = None) -> RiskAssessment:
        objects = list(objects or ())
        in_zone = [obj for obj in objects if obj.get("in_zone")]
        factors: list[str] = []
        score = 0

        if approach:
            score += 35
            factors.append(f"Train-approach input is active ({approach_source.lower()}).")

        if in_zone:
            count = len(in_zone)
            dwell = max(float(obj.get("dwell") or 0) for obj in in_zone)
            labels = ", ".join(sorted({str(obj.get("label", "object")).title() for obj in in_zone}))
            score += 45 + min(10, 5 * (count - 1))
            factors.append(
                f"{count} road user{'s' if count > 1 else ''} inside the danger zone ({labels})."
            )
            if dwell >= 20:
                score += 30
                factors.append(f"Occupancy has persisted for {dwell:.0f} s (20 s or longer).")
            elif dwell >= 10:
                score += 15
                factors.append(f"Occupancy has persisted for {dwell:.0f} s (10 s or longer).")
            elif dwell >= 4:
                score += 5
                factors.append(f"Occupancy is sustained at {dwell:.0f} s.")
            vulnerable = sorted(
                {str(obj.get("label", "")).lower() for obj in in_zone} & VULNERABLE_CLASSES
            )
            if vulnerable:
                score += 5
                factors.append(f"Vulnerable road user involved ({', '.join(vulnerable)}).")

        approaching = [obj for obj in objects if obj.get("approaching") and not obj.get("in_zone")]
        if approaching:
            count = min(len(approaching), APPROACHING_MAX_OBJECTS)
            score += APPROACHING_BASE_SCORE + APPROACHING_PER_EXTRA * (count - 1)
            nearest_eta = min(float(obj.get("eta") or 0.0) for obj in approaching)
            labels = ", ".join(sorted({str(obj.get("label", "object")).title()
                                       for obj in approaching[:APPROACHING_MAX_OBJECTS]}))
            factors.append(
                f"{count} road user{'s' if count > 1 else ''} moving towards the danger zone "
                f"({labels}); nearest projected entry in ~{nearest_eta:.1f} s."
            )
            if approach:
                score += 5
                factors.append("Approach input coincides with traffic closing on the zone.")

        if approach and in_zone:
            score += 10
            factors.append("Approach input and zone occupancy coincide.")

        score = max(0, min(100, int(round(score))))
        if score >= HIGH_RISK_SCORE:
            state = "HIGH RISK"
        elif score >= CAUTION_SCORE:
            state = "CAUTION"
        else:
            state = "SAFE"

        if state == "SAFE":
            reason = "Danger zone is clear and no train-approach input is active."
            factors = factors or ["No road user is inside the danger zone."]
        else:
            reason = " ".join(factor.rstrip(".") + "." for factor in factors)

        return RiskAssessment(state, score, reason, tuple(factors), now or datetime.now())
