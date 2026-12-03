"""SQLite persistence layer with session/case isolation."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from .config import DB_PATH


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseManager:
    """Thread-safe SQLite repository for replay sessions, observations, L1/L2/L3 outputs, and metadata."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS scenarios_meta (
                    case_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    data_origin TEXT NOT NULL,
                    description TEXT NOT NULL,
                    csv_path TEXT NOT NULL,
                    observation_count INTEGER NOT NULL,
                    start_timestamp TEXT,
                    end_timestamp TEXT,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS replay_sessions (
                    session_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    scenario_name TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    data_label TEXT NOT NULL,
                    status TEXT NOT NULL,
                    speed TEXT NOT NULL,
                    total_observations INTEGER NOT NULL,
                    processed_observations INTEGER NOT NULL DEFAULT 0,
                    valid_observations INTEGER NOT NULL DEFAULT 0,
                    rule_event_count INTEGER NOT NULL DEFAULT 0,
                    ai_anomaly_count INTEGER NOT NULL DEFAULT 0,
                    combined_alert_count INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT,
                    summary_json TEXT
                );

                CREATE TABLE IF NOT EXISTS observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    step_index INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    ambient REAL NOT NULL,
                    current REAL NOT NULL,
                    voltage REAL NOT NULL,
                    expected_temperature REAL,
                    temperature_deviation REAL,
                    FOREIGN KEY(session_id) REFERENCES replay_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS layer1_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    rule TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    first_hit TEXT NOT NULL,
                    confirm TEXT NOT NULL,
                    end_ts TEXT,
                    duration_minutes REAL NOT NULL,
                    open INTEGER NOT NULL,
                    peak_value REAL,
                    closed_reason TEXT,
                    FOREIGN KEY(session_id) REFERENCES replay_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS layer2_scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    window_start TEXT NOT NULL,
                    window_end TEXT NOT NULL,
                    segment TEXT NOT NULL,
                    reconstruction_error REAL NOT NULL,
                    threshold REAL NOT NULL,
                    is_anomaly INTEGER NOT NULL,
                    dominant_signal TEXT NOT NULL,
                    temperature_error REAL,
                    current_error REAL,
                    voltage_error REAL,
                    FOREIGN KEY(session_id) REFERENCES replay_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS layer3_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    source TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    start_ts TEXT NOT NULL,
                    confirm_ts TEXT NOT NULL,
                    end_ts TEXT,
                    duration_minutes REAL NOT NULL,
                    open INTEGER NOT NULL,
                    rules_triggered_json TEXT NOT NULL,
                    max_reconstruction_error REAL,
                    dominant_signal TEXT,
                    closed_reason TEXT,
                    FOREIGN KEY(session_id) REFERENCES replay_sessions(session_id) ON DELETE CASCADE
                );
                """
            )

    def upsert_scenario_meta(self, meta: Dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO scenarios_meta (
                    case_id, name, category, source_type, data_origin, description,
                    csv_path, observation_count, start_timestamp, end_timestamp,
                    metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    name=excluded.name,
                    category=excluded.category,
                    source_type=excluded.source_type,
                    data_origin=excluded.data_origin,
                    description=excluded.description,
                    csv_path=excluded.csv_path,
                    observation_count=excluded.observation_count,
                    start_timestamp=excluded.start_timestamp,
                    end_timestamp=excluded.end_timestamp,
                    metadata_json=excluded.metadata_json
                """,
                (
                    meta["case_id"],
                    meta["name"],
                    meta["category"],
                    meta["source_type"],
                    meta["data_origin"],
                    meta["description"],
                    meta["csv_path"],
                    int(meta["observation_count"]),
                    meta.get("start_timestamp"),
                    meta.get("end_timestamp"),
                    json.dumps(meta),
                    _utc_now_iso(),
                ),
            )

    def create_session(
        self,
        session_id: str,
        case_id: str,
        scenario_name: str,
        source_type: str,
        data_label: str,
        speed: str,
        total_observations: int,
    ) -> None:
        now = _utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO replay_sessions (
                    session_id, case_id, scenario_name, source_type, data_label,
                    status, speed, total_observations, started_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    case_id,
                    scenario_name,
                    source_type,
                    data_label,
                    "running",
                    speed,
                    total_observations,
                    now,
                    now,
                ),
            )

    def update_session_progress(
        self,
        session_id: str,
        status: str,
        speed: str,
        processed_observations: int,
        valid_observations: int,
        rule_event_count: int,
        ai_anomaly_count: int,
        combined_alert_count: int,
        summary: Optional[Dict[str, Any]] = None,
    ) -> None:
        now = _utc_now_iso()
        completed_at = now if status in ("completed", "stopped", "error") else None
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE replay_sessions SET
                    status=?,
                    speed=?,
                    processed_observations=?,
                    valid_observations=?,
                    rule_event_count=?,
                    ai_anomaly_count=?,
                    combined_alert_count=?,
                    updated_at=?,
                    completed_at=COALESCE(?, completed_at),
                    summary_json=COALESCE(?, summary_json)
                WHERE session_id=?
                """,
                (
                    status,
                    speed,
                    processed_observations,
                    valid_observations,
                    rule_event_count,
                    ai_anomaly_count,
                    combined_alert_count,
                    now,
                    completed_at,
                    json.dumps(summary) if summary is not None else None,
                    session_id,
                ),
            )

    def save_session_results(
        self,
        session_id: str,
        case_id: str,
        observations: List[Dict[str, Any]],
        layer1_events: List[Dict[str, Any]],
        layer2_scores: List[Dict[str, Any]],
        layer3_alerts: List[Dict[str, Any]],
    ) -> None:
        """Replace persisted results for this specific session_id cleanly."""
        with self.connect() as conn:
            conn.execute("DELETE FROM observations WHERE session_id=?", (session_id,))
            conn.execute("DELETE FROM layer1_events WHERE session_id=?", (session_id,))
            conn.execute("DELETE FROM layer2_scores WHERE session_id=?", (session_id,))
            conn.execute("DELETE FROM layer3_alerts WHERE session_id=?", (session_id,))

            conn.executemany(
                """
                INSERT INTO observations (
                    session_id, case_id, step_index, timestamp,
                    ambient, current, voltage, expected_temperature, temperature_deviation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        session_id,
                        case_id,
                        o["step_index"],
                        o["timestamp"],
                        o["ambient"],
                        o["current"],
                        o["voltage"],
                        o.get("expected_temperature"),
                        o.get("temperature_deviation"),
                    )
                    for o in observations
                ],
            )

            conn.executemany(
                """
                INSERT INTO layer1_events (
                    session_id, case_id, rule, severity, first_hit, confirm,
                    end_ts, duration_minutes, open, peak_value, closed_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        session_id,
                        case_id,
                        e["rule"],
                        e["severity"],
                        e["first_hit"],
                        e["confirm"],
                        e.get("end"),
                        e["duration_minutes"],
                        1 if e["open"] else 0,
                        e.get("peak_value"),
                        e.get("closed_reason", ""),
                    )
                    for e in layer1_events
                ],
            )

            conn.executemany(
                """
                INSERT INTO layer2_scores (
                    session_id, case_id, window_start, window_end, segment,
                    reconstruction_error, threshold, is_anomaly, dominant_signal,
                    temperature_error, current_error, voltage_error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        session_id,
                        case_id,
                        s["window_start"],
                        s["window_end"],
                        s["segment"],
                        s["reconstruction_error"],
                        s["threshold"],
                        1 if s["is_anomaly"] else 0,
                        s["dominant_signal"],
                        s.get("temperature_error"),
                        s.get("current_error"),
                        s.get("voltage_error"),
                    )
                    for s in layer2_scores
                ],
            )

            conn.executemany(
                """
                INSERT INTO layer3_alerts (
                    session_id, case_id, event_id, source, severity,
                    start_ts, confirm_ts, end_ts, duration_minutes, open,
                    rules_triggered_json, max_reconstruction_error, dominant_signal, closed_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        session_id,
                        case_id,
                        a["event_id"],
                        a["source"],
                        a["severity"],
                        a["start"],
                        a["confirm"],
                        a.get("end"),
                        a["duration_minutes"],
                        1 if a["open"] else 0,
                        json.dumps(a.get("rules_triggered", [])),
                        a.get("max_reconstruction_error"),
                        a.get("dominant_signal"),
                        a.get("closed_reason", ""),
                    )
                    for a in layer3_alerts
                ],
            )

    def list_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM replay_sessions ORDER BY started_at DESC LIMIT ?", (limit,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                if d.get("summary_json"):
                    d["summary"] = json.loads(d["summary_json"])
                out.append(d)
            return out

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM replay_sessions WHERE session_id=?", (session_id,)
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            if d.get("summary_json"):
                d["summary"] = json.loads(d["summary_json"])
            return d

    def get_session_details(self, session_id: str) -> Optional[Dict[str, Any]]:
        sess = self.get_session(session_id)
        if not sess:
            return None
        with self.connect() as conn:
            obs = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM observations WHERE session_id=? ORDER BY step_index ASC",
                    (session_id,),
                ).fetchall()
            ]
            l1 = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM layer1_events WHERE session_id=? ORDER BY first_hit ASC",
                    (session_id,),
                ).fetchall()
            ]
            l2 = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM layer2_scores WHERE session_id=? ORDER BY window_end ASC",
                    (session_id,),
                ).fetchall()
            ]
            l3 = []
            for r in conn.execute(
                "SELECT * FROM layer3_alerts WHERE session_id=? ORDER BY start_ts ASC",
                (session_id,),
            ).fetchall():
                d = dict(r)
                d["rules_triggered"] = json.loads(d.pop("rules_triggered_json", "[]"))
                l3.append(d)
        return {
            "session": sess,
            "observations": obs,
            "layer1_events": l1,
            "layer2_scores": l2,
            "layer3_alerts": l3,
        }

    def get_overview_metrics(self) -> Dict[str, Any]:
        with self.connect() as conn:
            scenarios_count = conn.execute("SELECT COUNT(*) FROM scenarios_meta").fetchone()[0]
            sessions_count = conn.execute("SELECT COUNT(*) FROM replay_sessions").fetchone()[0]
            l1_count = conn.execute("SELECT COUNT(*) FROM layer1_events").fetchone()[0]
            l2_anom_count = conn.execute(
                "SELECT COUNT(*) FROM layer2_scores WHERE is_anomaly=1"
            ).fetchone()[0]
            l2_total_count = conn.execute("SELECT COUNT(*) FROM layer2_scores").fetchone()[0]
            l3_rows = conn.execute(
                "SELECT source, COUNT(*) as cnt FROM layer3_alerts GROUP BY source"
            ).fetchall()
            dist = {"RULE_BASED": 0, "AI_BASED": 0, "COMBINED": 0}
            for r in l3_rows:
                dist[r["source"]] = r["cnt"]

            recent_alerts = []
            for r in conn.execute(
                "SELECT * FROM layer3_alerts ORDER BY start_ts DESC LIMIT 15"
            ).fetchall():
                d = dict(r)
                d["rules_triggered"] = json.loads(d.pop("rules_triggered_json", "[]"))
                recent_alerts.append(d)

            recent_l1 = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM layer1_events ORDER BY first_hit DESC LIMIT 15"
                ).fetchall()
            ]

            return {
                "total_scenarios": scenarios_count,
                "total_sessions": sessions_count,
                "total_rule_events": l1_count,
                "total_ai_anomalies": l2_anom_count,
                "total_ai_windows": l2_total_count,
                "total_combined_alerts": sum(dist.values()),
                "alert_distribution": dist,
                "recent_layer3_alerts": recent_alerts,
                "recent_layer1_events": recent_l1,
            }
