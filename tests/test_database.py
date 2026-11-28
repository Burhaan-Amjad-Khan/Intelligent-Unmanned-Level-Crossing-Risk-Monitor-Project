from datetime import datetime

import pytest

from database.db_manager import DatabaseManager
from risk_engine.risk_calculator import RiskAssessment


def assessment(state="CAUTION", score=50, reason="car in zone"):
    return RiskAssessment(state, score, reason, (), datetime.now())


def add(db, state="CAUTION", score=50, source="Demo scene", label="car", in_zone=True, **kwargs):
    return db.add_event(
        assessment(state, score),
        source=source,
        objects=[{"label": label, "in_zone": in_zone, "dwell": 3.2}],
        **kwargs,
    )


def test_event_roundtrip(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    add(db)
    rows = db.history()
    assert len(rows) == 1
    assert rows[0]["risk_level"] == "CAUTION"
    assert rows[0]["objects"] == "car"
    assert rows[0]["dwell_seconds"] == 3.2
    assert rows[0]["in_zone"] == 1


def test_zone_transition_detail_is_stored(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    add(db, event_type="ZONE_ENTRY", detail="Car #4")
    row = db.history()[0]
    assert row["event_type"] == "ZONE_ENTRY"
    assert row["detail"] == "Car #4"


def test_filters_by_risk_and_source(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    add(db, state="SAFE", score=0, source="Demo scene")
    add(db, state="HIGH RISK", score=95, source="Live camera")
    assert len(db.history(risk="HIGH RISK")) == 1
    assert len(db.history(source="Demo scene")) == 1
    assert len(db.history(risk="SAFE", source="Live camera")) == 0


def test_history_limit(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    for _ in range(5):
        add(db)
    assert len(db.history(limit=2)) == 2


def test_summary_counts(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    add(db, state="SAFE", score=0, event_type="RISK")
    add(db, state="HIGH RISK", score=95, event_type="ZONE_ENTRY")
    summary = db.summary()
    assert summary["total"] == 2
    assert summary["by_risk"]["HIGH RISK"] == 1
    assert summary["zone_entries"] == 1
    assert summary["last"]


def test_invalid_risk_level_is_rejected(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    with pytest.raises(ValueError, match="Unknown risk level"):
        db.add_event(assessment(state="UNKNOWN"))


def test_invalid_event_type_is_rejected(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    with pytest.raises(ValueError, match="Unknown event type"):
        add(db, event_type="SOMETHING")


def test_clear_removes_all_events(tmp_path):
    db = DatabaseManager(tmp_path / "events.db")
    add(db)
    db.clear()
    assert db.history() == []
