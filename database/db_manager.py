"""SQLite event store for risk states and danger-zone transitions."""

from __future__ import annotations

import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from config.settings import database_path

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    risk_score INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    source TEXT NOT NULL,
    objects TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    in_zone INTEGER NOT NULL,
    dwell_seconds REAL NOT NULL,
    approach INTEGER NOT NULL,
    reason TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp DESC);
"""

VALID_STATES = ("SAFE", "CAUTION", "HIGH RISK")
VALID_EVENTS = ("RISK", "ZONE_ENTRY", "ZONE_EXIT")


class DatabaseManager:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else database_path()
        self._ready = False
        self._init_lock = threading.Lock()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create the schema once per process; later calls are no-ops."""
        if self._ready:
            return
        with self._init_lock:
            if self._ready:
                return
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self._connection() as connection:
                connection.executescript(SCHEMA)
            self._ready = True
            logger.info("event store ready at %s", self.path)

    def add_event(self, assessment, *, event_type: str = "RISK", source: str = "LIVE CAMERA",
                  objects=(), approach: bool = False, detail: str = "",
                  timestamp=None) -> int:
        if event_type not in VALID_EVENTS:
            raise ValueError(f"Unknown event type '{event_type}'.")
        if assessment.state not in VALID_STATES:
            raise ValueError(f"Unknown risk level '{assessment.state}'.")
        self.initialize()

        records = list(objects or ())
        inside = [record for record in records if record.get("in_zone")]
        labels = [str(record.get("label", "object")).lower() for record in (inside or records)]
        dwell = max((float(record.get("dwell") or 0) for record in inside), default=0.0)
        values = (
            (timestamp or assessment.timestamp).isoformat(timespec="seconds"),
            event_type,
            assessment.state,
            int(assessment.score),
            source,
            ", ".join(labels) if labels else "none",
            detail,
            len(inside),
            round(dwell, 2),
            int(bool(approach)),
            assessment.reason,
        )
        try:
            with self._connection() as connection:
                cursor = connection.execute(
                    "INSERT INTO events(timestamp,event_type,risk_level,risk_score,source,objects,"
                    "detail,in_zone,dwell_seconds,approach,reason) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    values,
                )
                return int(cursor.lastrowid)
        except sqlite3.Error as exc:
            raise RuntimeError(f"Database write failed: {exc}") from exc

    def history(self, limit: int = 300, risk: str | None = None,
                source: str | None = None) -> list[dict]:
        self.initialize()
        query, filters, arguments = "SELECT * FROM events", [], []
        if risk and risk != "All":
            filters.append("risk_level = ?")
            arguments.append(risk)
        if source and source != "All":
            filters.append("source = ?")
            arguments.append(source)
        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY timestamp DESC, id DESC LIMIT ?"
        arguments.append(max(1, int(limit)))
        try:
            with self._connection() as connection:
                return [dict(row) for row in connection.execute(query, arguments).fetchall()]
        except sqlite3.Error as exc:
            raise RuntimeError(f"Database read failed: {exc}") from exc

    def summary(self) -> dict:
        self.initialize()
        with self._connection() as connection:
            total = connection.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            by_risk = {
                row["risk_level"]: row["count"]
                for row in connection.execute(
                    "SELECT risk_level, COUNT(*) AS count FROM events GROUP BY risk_level")
            }
            entries = connection.execute(
                "SELECT COUNT(*) FROM events WHERE event_type = 'ZONE_ENTRY'").fetchone()[0]
            last = connection.execute(
                "SELECT timestamp FROM events ORDER BY timestamp DESC, id DESC LIMIT 1").fetchone()
        return {
            "total": int(total),
            "by_risk": by_risk,
            "zone_entries": int(entries),
            "last": last["timestamp"] if last else None,
        }

    def clear(self) -> None:
        self.initialize()
        with self._connection() as connection:
            connection.execute("DELETE FROM events")
