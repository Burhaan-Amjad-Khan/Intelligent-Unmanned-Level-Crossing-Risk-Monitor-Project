"""The PDF event report: builds from live rows, is a real PDF and states the scope."""

from tools.event_report import build_event_report


def rows():
    return [
        {
            "timestamp": "2026-12-09T10:31:04", "event_type": "ZONE_ENTRY",
            "risk_level": "CAUTION", "risk_score": 45, "source": "Demo scene (simulated)",
            "objects": "car", "detail": "Car #4", "in_zone": 1, "dwell_seconds": 0.0,
            "approach": 0, "reason": "1 road user inside the danger zone (Car).",
        },
        {
            "timestamp": "2026-12-09T10:31:40", "event_type": "RISK",
            "risk_level": "HIGH RISK", "risk_score": 95, "source": "Demo scene (simulated)",
            "objects": "car, truck", "detail": "", "in_zone": 2, "dwell_seconds": 21.0,
            "approach": 1, "reason": "Train-approach input is active; occupancy persisted.",
        },
    ]


def test_report_builds_a_valid_pdf():
    pdf = build_event_report(rows(), source_note="test scope")
    assert pdf[:5] == b"%PDF-"
    assert pdf.rstrip().endswith(b"%%EOF")
    assert len(pdf) > 2000


def test_report_handles_empty_rows():
    pdf = build_event_report([], source_note="empty")
    assert pdf[:5] == b"%PDF-"


def test_report_mentions_scope_and_title():
    pdf = build_event_report(rows(), source_note="filters applied").decode("latin-1")
    assert "filters applied" in pdf
    assert "Level-Crossing Risk Monitor" in pdf
