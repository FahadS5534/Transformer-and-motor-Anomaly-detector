# Motor Integration Audit — `transformer_system` & Provided Motor Module

**Audit Date:** 2026-12-03  
**Target Workspace:** `D:\power-sentinal-ai\transformer_system\`  
**Provided Motor Source:** `C:\Users\fahad\Downloads\motor\motor\` (reference history & docs also inspected in `F:\power-sentinel\`)

---

## 1. Executive Summary

`transformer_system` is a complete, working **Transformer Monitoring & Predictive Maintenance** application (FastAPI + SQLite + React 19/TypeScript/Vite/Tailwind v4 + Recharts) built around the frozen Keras LSTM Autoencoder (`models/final_lstm_autoencoder.keras`, input `(96, 3)`, 15-minute steps, threshold `0.24316641199165895`). All 15 existing transformer pytest checks and the frontend TypeScript/Vite production build pass prior to integration.

The provided Motor module (`C:\Users\fahad\Downloads\motor\motor\`) contains a partial FastAPI/SQLAlchemy implementation for motor predictive maintenance (`motor_config.yaml`, 10 SQLAlchemy models, R1–R7 rule evaluators, state machine, feature/physics helpers, health/DQ calculators, simulation/replay/dummy feed stubs, WebSocket manager, and REST routes). However, several core pipelines are incomplete, disconnected, or buggy, and the module is coupled to an older project structure (`app.core.database`, `app.core.security`).

This audit documents both codebases, identifies all gaps and risks, and defines the exact integration architecture to turn `transformer_system/` into one unified application with two independent monitoring modules: **Transformer Monitoring (preserved untouched)** and **Motor Monitoring + ESP32 IoT (completed & integrated)**.

---

## 2. Existing `transformer_system` Inventory (Protected)

### 2.1 Backend (`transformer_system/backend/`)
- **Entrypoint:** `app/main.py` (`create_app(generate_reports_on_startup=True)` with `lifespan` initializing `DatabaseManager`, `SystemConfig`, `FrozenModelService`, scenario catalog, and `ReplayManager`).
- **Database:** `app/database.py` using raw `sqlite3` against `backend/transformer_monitoring.db` (WAL mode, foreign keys ON).
  - Existing tables and current row counts (must be preserved untouched):
    - `scenarios_meta`: 21 rows
    - `replay_sessions`: 11 rows
    - `observations`: 1,152 rows
    - `layer1_events`: 2 rows
    - `layer2_scores`: 582 rows
    - `layer3_alerts`: 1 row
- **Frozen ML & Detection Pipeline:**
  - `app/config.py`: Frozen constants (`FROZEN_WINDOW_SIZE = 96`, `FROZEN_INTERVAL_MINUTES = 15`, `FROZEN_FEATURES = ("temperature_deviation", "current", "voltage")`, `FROZEN_ANOMALY_THRESHOLD = 0.24316641199165895`).
  - `app/preprocessing.py`: Seasonal monthly baseline lookup (`final_seasonal_temperature_baseline.json`), gap detection, `(96, 3)` windowing, `StandardScaler` transform.
  - `app/model_service.py`: Cross-platform `.keras` loader (TensorFlow on x86_64 `<3.13`, verified NumPy archive runner on `win_arm64` / Python 3.14).
  - `app/layer1_rules.py`, `app/layer2_anomaly.py`, `app/layer3_engine.py`, `app/replay_engine.py`, `app/scenario_generator.py`, `app/scenario_validator.py`, `app/reporting.py`.
- **API Routers:** `/api/v1/health`, `/api/v1/overview`, `/api/v1/monitoring/live`, `/api/v1/layer1/rules`, `/api/v1/layer2/anomaly`, `/api/v1/layer3/alerts`, `/api/v1/sessions*`, `/api/v1/config`, `/api/v1/scenarios*`, `/api/v1/replay/*`, `/api/v1/reports/*`, and WebSocket `/ws/replay`.
- **Python Environment:** `backend/.venv` (Python 3.14.0rc3, `win_arm64`). Installed: `fastapi`, `uvicorn`, `pydantic`, `numpy`, `pandas`, `scikit-learn`, `joblib`, `h5py`, `keras`, `websockets`, `httpx`, `pytest`, `python-docx`, `python-multipart`. Missing for motor: `sqlalchemy`, `pyyaml`.

### 2.2 Frontend (`transformer_system/frontend/`)
- **Stack:** React `19.1.0`, React Router `7.6.0`, TypeScript `5.8.0`, Vite `6.3.5`, Tailwind CSS `4.1.0` (`@tailwindcss/vite`), Recharts `2.15.3`, Lucide React `0.511.0`.
- **Design System (`src/index.css`):** Dark industrial engineering console (`--bg-canvas: #0e1116`, `--bg-panel: #151921`, `--bg-panel-alt: #1b202b`, `--border-subtle: #282f3d`, `--accent-teal: #2dd4bf`, `.eng-panel`, `.eng-subpanel`, `.mono-num`).
- **Existing Pages (9):** `OverviewPage`, `MonitoringPage`, `LaboratoryPage`, `CustomSimulationPage`, `AIAnomalyPage`, `RulesPage`, `CombinedAlertsPage`, `ReportsPage`, `ConfigurationPage`.
- **Vite Proxy (`vite.config.ts`):** Proxies `/api` -> `http://127.0.0.1:8000` and `/ws` -> `ws://127.0.0.1:8000`.

### 2.3 Baseline Verification (Before Integration)
- `pytest -v transformer_system\tests`: **15/15 passed** in `12.02s`.
- `npm run build` (`tsc -b && vite build`): **passed** in `6.45s` (`2070` modules transformed).

---

## 3. Provided Motor Folder Audit (`C:\Users\fahad\Downloads\motor\motor\`)

### 3.1 Reusable Components
- `motor_config.yaml` & `config.py`: Clean YAML-driven single source of truth with startup validations (watchdog timings, spike vs range, health weights summing to 100, contiguous health bands).
- `models/` (10 SQLAlchemy tables): `motor_readings`, `motor_features`, `motor_rule_events`, `motor_runs`, `motor_baselines`, `motor_state_events`, `motor_health_history`, `motor_alerts`, `motor_alert_hit_history`, `motor_runtime_state` — all table names prefixed `motor_*`, completely disjoint from transformer tables.
- `schemas/` (`ingest.py`, `rule.py`, `run.py`): Well-defined Pydantic v2 contracts.
- `rules/` (`r1`–`r7`, `types.py`, `overlap.py`): Core rule evaluator functions and R2-suppresses-R1 health overlap logic.
- `health.py` & `data_quality.py`: Weighted health formula (`R1:5, R2:18, R3:17, R4:20, R5:12, R6:10, R7:18`), severity factors (`0, 0.35, 1.0`), 5 bands (`Healthy`, `Good`, `Degraded`, `Poor`, `Critical`), and separate `valid/5 * 100` DQ score.
- `physics.py`: `expected_steady_temp`, `expected_transient_temp`, `calculate_residual`, `update_ewma`, `residual_sigma`, `update_cusum`.
- `ws.py`: Channel-isolated WebSocket endpoints `/ws/motor` and `/ws/motor/{motor_id}/state`.
- `routes/`: Endpoint structure under `/motor/*` (to be mounted under `/api/v1/motor/*`).

### 3.2 Incomplete, Disconnected, or Buggy Components Found

| Area | Exact Issue Found in Provided Motor Code | Required Fix |
|---|---|---|
| **Core DB & App Wiring** | Imports `app.core.database` (`Base`, `get_db`, `SessionLocal`) and `app.core.security` (`create_access_token`), which do not exist in `transformer_system`. | Create `backend/app/motor/database.py` using SQLAlchemy bound to `DB_PATH` (`transformer_monitoring.db`), WAL + FK pragmas, `init_motor_schema()`, and additive schema verification without altering transformer tables. |
| **Source Isolation (`validity.py`)** | `get_sensor_history(motor_id, sensor)` omits `source` from key. `SIMULATION`/`DUMMY`/`REPLAY` pollute `LIVE` flatline/spike history. | Key validity history by `(motor_id, source, sensor)` and persist last valid values/timestamps per source in `MotorRuntimeState`. |
| **Timestamp & Duplicate Validation** | `service.py` checks `ts < last_reading.ts` only; duplicate timestamps (`ts == last_reading.ts`) are accepted silently; device identity is not validated or tracked. | Reject `ts == last_ts` as `DUPLICATE_TIMESTAMP` (HTTP 422 or flagged rejection as appropriate), `ts < last_ts` as `OUT_OF_ORDER_TIMESTAMP` (HTTP 422), validate timezone-aware/UTC conversion, and validate/track device identity. |
| **State Machine (`state_machine.py`)** | Never transitions `COOLING -> OFF` (`off_s`, `off_current_fraction` unused). `starting_min_s`, `stop_s`, `sensor_error_hold_s`, `sensor_error_clear_good_s` defined in YAML but unused. Watchdog alert `STARTUP_WATCHDOG` not emitted in `service.py`. | Implement full hysteresis timers (`starting_min_s`, `starting_watchdog_s`, `stop_s`, `off_s`, `sensor_error_hold_s`, `sensor_error_clear_good_s`), `COOLING -> OFF`, gap handling, and single-episode `STARTUP_WATCHDOG` alert emission. |
| **Feature Pipeline (`features.py`, `service.py`)** | `vibration_rate_per_min` is never computed. `fit_cooling_tau` hardcodes `8` and `0.5` instead of reading `cfg.features` and never checks `tau_fit_min_r2` (`0.80`). `degree_minutes_window`, `degree_minutes_lifetime`, and `cycle_count_abnormal` are permanently `0`. | Compute `vibration_rate_per_min` from reporting interval; compute $R^2$ in `fit_cooling_tau` using config values; implement rolling 60-min and lifetime degree-minutes with gap-safe integration; implement `cycle_count_abnormal` with hysteresis and min gap. |
| **Physics & R4 (`service.py`, `physics.py`)** | `physics.py` is never called! `expected_temp_C`, `residual_K`, `ewma_residual_K`, `cusum_pos`, `cusum_neg` are always `None`. `service.py` passes `normal_load=True, normal_ambient=True` unconditionally to `evaluate_r4`. | Compute expected temperature & residual when valid inputs exist (and motor is running/warm, never fabricating when inputs missing); persist EWMA/CUSUM in `MotorRuntimeState`; compute real `normal_load` and `normal_ambient` checks using `load_band_pct` and `ambient_band_pct`. |
| **Baselines & R1/R5 (`baseline.py`, `service.py`)** | `service.py` passes `None` to `evaluate_r1` and only passes `baseline_tau_s` for `SIMULATION`. `BaselineStore` is in-memory only and never persists to `motor_baselines` table or updates rolling baselines from valid data. | Implement DB-backed + cached rolling baseline updates (`rolling_window=500`, `min_samples=30`) per `(motor_id, source, metric)` from valid readings; keep `LIVE`/`RECORDED` cold-start honest (no fabricated baselines); seed `SIMULATION`/`DUMMY` explicitly as `seeded=True`; snapshot/restore for `REPLAY`. |
| **Rules Persistence & Alerting (`service.py`, `alerting.py`)** | `persistence_warn_n`, `persistence_crit_n`, `clear_n` are unused; `runtime.rule_state` is never updated. `alerting.py` never clears alerts when rules recover, never increments `hit_count` on re-triggers, and never emits `ESCALATION` when 2+ rules are Critical within 60s. | Implement per-rule persistence counters in `runtime.rule_state` (frozen during `SKIPPED`/`UNAVAILABLE`), rule event transitions, alert hit-count increments, auto-clear after `clear_n` Normal evaluations, and `ESCALATION` alert generation. |
| **Protective Trip (`service.py`, `protective.py`, `state.py`)** | `service.py` passes `max(0, casing_count - 1)` and `max(0, current_count - 1)`, which are always `0`! Trip never triggers, never latches in `runtime.protective_trip_latched`, and `/state/reset` resets unconditionally without `reset_requires_below_for_s` (30s) or `valid_sensors >= 3` check, nor records trip event history. | Persist consecutive trip counters in `MotorRuntimeState`; latch `protective_trip_latched` and emit `PROTECTIVE_TRIP` alert + trip history record (`motor_protective_trips`); enforce safe recovery check (`reset_requires_below_for_s` & `valid_sensors >= 3`) on reset/acknowledge. |
| **Simulation & Scenario Control (`routes/scenario.py`, `simulation.py`, `routes/simulation.py`)** | `routes/scenario.py` only adds metadata to `_active` dict without feeding data. `simulation.py` has 6 scenarios (`NORMAL`, `HIGH_TEMPERATURE`, `VERY_HIGH_TEMPERATURE`, `HIGH_LOAD`, `ABNORMAL_HEATING`, `COOLING_PROBLEM`) but lacks pause/resume/reset/speed-change, uses blocking `time.sleep` thread without WS broadcast, and relies on `SessionLocal`. | Build an asyncio/managed `MotorSimulationManager` supporting all 6 documented scenarios (plus optional parameter overrides), `start`/`pause`/`resume`/`stop`/`reset`/`speed`, real-time WS broadcast, and `SIMULATION` source isolation. |
| **Replay & CSV (`replay_route.py`, `runs.py`)** | `replay_run` runs synchronously inside HTTP request without speed/pause/resume/stop/reset or WS broadcast, and does not snapshot/restore runtime or baseline state. CSV export/import works minimally but lacks full validation/error handling and `SIMULATION` replay support. | Build `MotorReplayManager` supporting `start`/`pause`/`resume`/`stop`/`reset`/`speed`, timestamp-ordered playback, source isolation (`REPLAY`), snapshot preservation, WS broadcast, and CSV import/export validation. |
| **ESP32 IoT & Device Status** | No firmware project exists; no device heartbeat/status tracking (`motor_devices`); no device auth/key check; `IngestPayload` uses `extra="forbid"` and lacks optional device telemetry (`wifi_rssi`, `uptime_s`, `firmware_version`, `device_id`). | Create `iot/esp32_motor_monitor/` firmware (DHT22, DS18B20, INA219, SW-420, Wi-Fi retry/backoff, offline ring buffer, config template without secrets), add `motor_devices` table & `/api/v1/motor/devices*` endpoints with configurable heartbeat timeout and API key auth, and create IoT simulator/test client. |
| **WebSocket (`ws.py`)** | Uses `list.remove()` without disconnect guard (can raise `ValueError`) and iterates live list during broadcast without dead-socket cleanup; does not broadcast state transitions to `/ws/motor/{motor_id}/state`. | Harden WS manager with safe connect/disconnect, dead-socket pruning, heartbeats, and broadcast on both reading and state channels. |

---

## 4. Compatibility & Conflict Analysis

### 4.1 Dependency Conflicts
- **Python:** Adding `sqlalchemy>=2.0.0` and `pyyaml>=6.0` to `transformer_system/backend/requirements.txt` introduces **zero conflicts** with existing FastAPI/Pydantic v2/NumPy/Pandas/Keras dependencies.
- **Node/Frontend:** Existing React 19 + TypeScript + Tailwind v4 + Recharts + Lucide stack already provides everything needed for Motor pages — **zero new npm packages required**.

### 4.2 API Namespace & Conflicts
- Existing transformer routes live under `/api/v1/*` (`/health`, `/overview`, `/monitoring/live`, `/layer1/rules`, `/layer2/anomaly`, `/layer3/alerts`, `/scenarios*`, `/replay/*`, `/reports/*`, `/config`) and `/ws/replay`.
- Motor routes will live cleanly under `/api/v1/motor/*` and WebSockets under `/ws/motor` and `/ws/motor/{motor_id}/state`.
- One unified overview endpoint `/api/v1/unified/overview` (or extending `/api/v1/overview` additively without breaking existing keys!) can supply combined Transformer + Motor status while keeping `/api/v1/overview` 100% backward-compatible.

### 4.3 Database Compatibility
- Transformer uses raw `sqlite3` on `transformer_system/backend/transformer_monitoring.db`.
- Motor will use SQLAlchemy ORM pointing to the exact same SQLite file (`DB_PATH`), with `PRAGMA journal_mode=WAL;`, `PRAGMA foreign_keys=ON;`, and `timeout=30.0` to avoid SQLite lock contention.
- All motor tables use the `motor_*` prefix (`motor_readings`, `motor_features`, `motor_rule_events`, `motor_runs`, `motor_baselines`, `motor_state_events`, `motor_health_history`, `motor_alerts`, `motor_alert_hit_history`, `motor_runtime_state`, `motor_devices`, `motor_protective_trips`) — zero table or FK collisions with transformer tables.

### 4.4 WebSocket Compatibility
- Transformer uses `/ws/replay`.
- Motor uses `/ws/motor` (query params `motor_id`, `source`) and `/ws/motor/{motor_id}/state`.
- Vite proxy already forwards `/ws` -> `ws://127.0.0.1:8000`, so all three WS routes work seamlessly through Vite dev server and direct backend connections.

---

## 5. Hardware Integration & Electrical Safety Risks

> [!WARNING]
> **Critical Hardware Specification Discrepancy Identified:**
> The provided `motor_config.yaml` specifies `rated_voltage_V: 230.0`, `rated_current_mA: 2000.0`, `rated_power_W: 460.0` and `voltage_V` range `[0.0, 260.0]`, while the documented sensor list specifies an **INA219** voltage/current/power sensor.
>
> **The INA219 is a low-voltage DC-only sensor rated for 0–26 V DC bus voltage and cannot measure 230 V AC mains.** Connecting an INA219 directly to 230 V AC mains creates severe electrocution, fire, and hardware destruction hazards.

### Mitigation & Safe Engineering Approach
1. **Document clearly** in `MOTOR_HARDWARE_WIRING.md` and `MOTOR_IOT_SETUP.md`:
   - **Bench / Low-Voltage DC Prototype Mode (INA219):** Safe for 5 V–24 V DC bench motor testing (e.g., 12 V DC motor, `rated_voltage_V: 12.0`).
   - **Mains AC Mode (230 V AC):** Requires **galvanically isolated** AC sensing hardware (e.g., non-invasive split-core CT `SCT-013` + burden/bias circuit or isolated Hall-effect `ACS712` module with proper mains creepage/clearance, plus isolated AC voltage transformer `ZMPT101B` — NEVER an INA219).
2. **Software Configurability:** Support motor electrical profiles (`dc_bench_12v`, `dc_bench_24v`, or `ac_isolated_230v` via test/isolated telemetry) in `motor_config.yaml` and runtime motor configuration so thresholds like `voltage_warning` and `rated_voltage_V` match the actual configured supply without hardcoding unsafe assumptions.
3. **Physical Verification Boundary:** Because physical ESP32/sensor hardware is not attached in this environment, firmware compilation/structure and end-to-end HTTP/WebSocket ingestion will be verified with a realistic ESP32 HTTP test client/simulator, and physical hardware tests will be explicitly marked as pending physical bench verification.

---

## 6. Target Integration Architecture

- **Backend:** `transformer_system/backend/app/motor/` mounted into `app/main.py` alongside existing transformer routers.
- **Frontend:** `transformer_system/frontend/src/modules/motor/` (or `pages/motor/` + `components/motor/` + `services/motorApi.ts` + `context/MotorContext.tsx`) integrated into `App.tsx` and `Layout.tsx` using the exact existing dark industrial `.eng-panel` design system.
- **IoT Firmware:** `transformer_system/iot/esp32_motor_monitor/` with Arduino/PlatformIO C++ firmware, configuration template (`secrets.example.h`), and Python IoT test/simulator tool.
- **Simulation Data & Tests:** `transformer_system/simulation_data/motor/` and `transformer_system/tests/motor/`, `tests/iot/`, `tests/integration/`.
- **Documentation:** `transformer_system/docs/phases/phase_01..07.*`, `CHANGELOG.md`, `MOTOR_*` guides, `DATABASE_DOCUMENTATION.md`, `TRANSFORMER_REGRESSION_VERIFICATION.md`, and `FINAL_IMPLEMENTATION_REPORT.md`.
