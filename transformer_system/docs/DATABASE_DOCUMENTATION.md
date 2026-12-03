# Database Documentation — Transformer & Motor Unified SQLite Schema

**Database File:** `transformer_system/backend/transformer_monitoring.db`  
**Pragmas Enforced:** `PRAGMA journal_mode=WAL;`, `PRAGMA foreign_keys=ON;`, `PRAGMA busy_timeout=30000;`

---

## 1. Preserved Transformer Tables (Raw `sqlite3` via `app/database.py`)

| Table | Purpose | Existing Data Preserved |
|---|---|---|
| `scenarios_meta` | 20 prepared + custom transformer scenarios | 21 rows preserved |
| `replay_sessions` | Transformer replay execution sessions (`session_id` PK) | 11 rows preserved |
| `observations` | 15-min transformer telemetry (`ambient`, `current`, `voltage`, `temperature_deviation`) | 1,152 rows preserved |
| `layer1_events` | Transformer Layer 1 rule events | 2 rows preserved |
| `layer2_scores` | Frozen LSTM Autoencoder `(96, 3)` MSE reconstruction scores | 582 rows preserved |
| `layer3_alerts` | Combined `RULE_BASED` / `AI_BASED` / `COMBINED` alerts | 1 row preserved |

---

## 2. Integrated Motor & IoT Tables (SQLAlchemy via `app/motor/database.py`)

All motor tables are isolated from transformer tables with `motor_*` naming, `CHECK` source constraints (`'LIVE','DUMMY','RECORDED','REPLAY','SIMULATION'`), and `(motor_id, source, ...)` composite indexes.

| Table | Primary Key / Unique Constraints | Purpose |
|---|---|---|
| `motor_readings` | `id` (UUID), indexed `(motor_id, source, ts)` and `(run_id, ts)` | Raw + validated sensor values, `validity_status` JSON, `raw_value` JSON, `device_id`, `motor_state` |
| `motor_features` | `id` (UUID), indexed `(motor_id, source, ts)` | Medians, EMA, power (`derived`/`device`), `vibration_rate_per_min`, `delta_t`, `rise_rate_c_per_min`, `tau_s`, `cycle_count_abnormal`, `degree_minutes_window`, `degree_minutes_lifetime`, `expected_temp_C`, `residual_K`, EWMA, CUSUM |
| `motor_runtime_state` | `UNIQUE(motor_id, source)` | Per-source state machine, timers (`starting_entered_at`, `stop_pending_since`, `off_pending_since`, `sensor_error_clear_since`), `rule_state` JSON, `casing_trip_count`, `current_trip_count`, `protective_trip_latched`, `degree_minutes_*`, sliding windows |
| `motor_rule_events` | `id` (UUID), indexed `(motor_id, source, rule_id, ts)` | R1–R7 evaluation records (`status`, `level`, `value`, `threshold`, `reason`, `reason_code`) |
| `motor_health_history` | `id` (UUID), indexed `(motor_id, source, ts)` | Health score (`0–100`), band (`Healthy`–`Critical`), status (`OK`/`PROVISIONAL`/`PROTECTIVE_TRIP`), breakdown JSON |
| `motor_baselines` | `UNIQUE(motor_id, source, metric)` | Rolling (`window=500`) baseline stats (`mean`, `std`, `min`, `max`, `p50`, `p95`, `sample_count`, `seeded`) |
| `motor_state_events` | `id` (UUID), indexed `(motor_id, source, ts)` | Audit trail of `OFF`, `STARTING`, `RUNNING`, `COOLING`, `SENSOR_ERROR` transitions |
| `motor_runs` | `run_id` unique | Run metadata, `original_run_id`, `baseline_snapshot` JSON, `status` |
| `motor_alerts` | `id` (UUID), indexed `(motor_id, source, status, last_seen_ts)` | Deduplicated `ACTIVE`/`CLEARED` alerts (`RULE_WARNING`, `RULE_CRITICAL`, `ESCALATION`, `PROTECTIVE_TRIP`) |
| `motor_alert_hit_history` | FK `alert_id -> motor_alerts.id ON DELETE CASCADE` | Evidence snapshots per qualifying trigger/escalation/cooldown hit |
| `motor_protective_trips` | `id` (UUID), indexed `(motor_id, source, latched_at)` | Software protective trip latch, acknowledgement, and reset audit log |
| `motor_devices` | `device_id` unique | ESP32 node registration, SHA-256 `api_key_hash`, `hardware_profile`, `heartbeat_timeout_s`, `last_seen_ts`, `wifi_rssi`, `uptime_s`, `sensor_health_json` |

---

## 3. Non-Destructive Schema Initialization

`ensure_motor_schema()` runs at FastAPI startup (`app/main.py` lifespan) using `Base.metadata.create_all()` plus `PRAGMA table_info(motor_runtime_state)` additive `ALTER TABLE` checks — ensuring zero data loss on existing databases.
