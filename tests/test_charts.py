"""The analytics helpers must survive real database shapes, not just fixtures.

Regression: a database hour containing two different risk levels used to crash
the history page with ``cannot reindex on an axis with duplicate labels``.
"""

from dashboard.charts import _frame, _hourly_counts, events_by_hour, risk_landscape_3d


def _rows():
    return [
        {"timestamp": "2026-03-01 09:10:00", "event_type": "RISK", "risk_level": "HIGH RISK",
         "approach": 0, "dwell_seconds": None},
        {"timestamp": "2026-03-01 09:45:00", "event_type": "RISK", "risk_level": "CAUTION",
         "approach": 1, "dwell_seconds": 4.2},
        {"timestamp": "2026-03-01 14:00:00", "event_type": "RISK", "risk_level": "SAFE",
         "approach": 0, "dwell_seconds": None},
    ]


def test_an_hour_with_several_risk_levels_keeps_one_row_per_level():
    counts = _hourly_counts(_frame(_rows()))
    nine = counts[(counts["hour"] == "09:00") & (counts["events"] > 0)]
    assert int(nine["events"].sum()) == 2
    assert set(nine["risk_level"]) == {"HIGH RISK", "CAUTION"}


def test_all_24_hours_are_present_and_event_totals_are_preserved():
    counts = _hourly_counts(_frame(_rows()))
    assert counts["hour"].nunique() == 24
    assert int(counts["events"].sum()) == 3
    assert (counts["events"] >= 0).all()


def test_events_by_hour_draws_without_raising():
    events_by_hour(_rows())  # bare Streamlit mode renders these calls as no-ops
    events_by_hour([])  # an empty history shows the info message instead


def test_risk_landscape_3d_draws_with_real_and_empty_histories():
    risk_landscape_3d(_rows())  # 24x3 surface, mixed risk levels in one hour
    risk_landscape_3d([])  # empty history shows the info message instead
