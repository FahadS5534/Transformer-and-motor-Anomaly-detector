# Phase 02 & 03 Report — Motor Backend, Simulation, Replay & CSV Integration

**Phases:** 2 (Motor Backend) & 3 (Simulation, Replay & CSV)  
**Date:** 2026-12-03  
**Status:** Completed & Tested  

---

## 1. What Was Implemented

### 1.1 Database & Configuration Foundation
- Added `sqlalchemy>=2.0.0` and `pyyaml>=6.0` to `transformer_system/backend/requirements.txt` and installed into `backend/.venv`.
- Created `backend/app/motor/database.py` binding SQLAlchemy to `transformer_monitoring.db` with WAL mode, `PRAGMA foreign_keys=ON`, `busy_timeout=30000`, non-destructive `ensure_motor_schema()`, and test session-factory override support.
- Added `MotorDevice` (`motor_devices`) and `MotorProtectiveTripEvent` (`motor_protective_trips`) alongside all 10 `motor_*` tables (`motor_readings`, `motor_features`, `motor_rule_events`, `motor_runs`, `motor_baselines`, `motor_state_events`, `motor_health_history`, `motor_alerts`, `motor_alert_hit_history`, `motor_runtime_state`).
- Extended `motor_config.yaml` and `config.py` with `electrical_profiles` (`dc_bench_12v`, `dc_bench_24v`, `ac_isolated_230v`) and `iot` settings (`heartbeat_timeout_s`, `auth_mode`, `max_future_skew_s`, `max_gap_reset_s`).

### 1.2 Sensor Processing, State Machine, Physics, Rules R1–R7 & Protection
- **Validation (`validity.py`):** Fixed cross-source leakage by keying sensor histories by `(motor_id, source, sensor)`. Fixed spike detection key lookup (`range_key` mapping `ina219` -> `current_mA`, `ds18b20` -> `t_motor`, `dht22_temperature` -> `t_amb`). Enforced `DUPLICATE_TIMESTAMP` (`422`), `OUT_OF_ORDER_TIMESTAMP` (`422`), and `LIVE` future-skew rejection.
- **State Machine (`state_machine.py`):** Implemented full `OFF`, `STARTING`, `RUNNING`, `COOLING`, `SENSOR_ERROR` transitions with persisted `starting_min_s`, `starting_watchdog_s`, `stop_s`, `off_s`, `sensor_error_clear_good_s`, `COOLING -> OFF` transition, timestamp-gap handling, and single-episode `STARTUP_WATCHDOG` alert emission.
- **Features & Physics (`features.py`, `physics.py`, `service.py`):** Wired `vibration_rate_per_min`, `fit_cooling_tau` with config `min_points`/`min_delta_t`/`min_r2` ($R^2 \ge 0.80$), gap-safe rolling/lifetime `degree_minutes_window` & `degree_minutes_lifetime` (R7), hysteresis-guarded `cycle_count_abnormal` (R6), and physics `expected_temp_C`, `residual_K`, `ewma_residual_K`, `cusum_pos`, `cusum_neg` (never fabricated on missing inputs or `OFF`/`SENSOR_ERROR`).
- **Baselines (`baseline.py`):** Implemented DB-backed rolling baselines (`rolling_window=500`, `min_samples=30`) per `(motor_id, source, metric)`. `LIVE`/`RECORDED` remain cold until `min_samples` are observed; `SIMULATION`/`DUMMY` use explicit `seeded=True` baselines; `REPLAY` snapshots and restores baseline state.
- **Rules R1–R7 (`rules/`):** Wired real baseline to R1, real `normal_load` & `normal_ambient` band checks to R4, real `tau_s` baseline to R5, `cycle_count_abnormal` to R6, `degree_minutes_window` to R7, and stateful persistence (`persistence_warn_n=2`, `persistence_crit_n=3`, `clear_n=5`) preserving debounce state during `SKIPPED`/`UNAVAILABLE`.
- **Protective Trip (`protective.py`, `routes/state.py`):** Fixed the `max(0, count - 1)` counter reset bug, persisted consecutive casing/current trip counters and latch in `MotorRuntimeState`, recorded `MotorProtectiveTripEvent` history, enforced `reset_requires_below_for_s=30` & `valid_sensors>=3` on reset, and overrode health to `0.0 / Critical / PROTECTIVE_TRIP` until reset.
- **Alerting & WebSockets (`alerting.py`, `ws.py`):** Added deduplication, hit-history evidence recording on qualifying triggers/cooldown/escalation, auto-clear on confirmed recovery, `ESCALATION` on >=2 Critical rules within 60s, and hardened `/ws/motor` and `/ws/motor/{motor_id}/state` with dead-socket pruning.

### 1.3 Simulation, Replay & CSV
- **Six Simulation Scenarios (`simulation.py`, `routes/simulation.py`):** Implemented `NORMAL`, `HIGH_TEMPERATURE`, `VERY_HIGH_TEMPERATURE`, `HIGH_LOAD`, `ABNORMAL_HEATING`, `COOLING_PROBLEM` with configurable parameters, background execution, WebSocket broadcasting, and `start`/`pause`/`resume`/`stop`/`reset`/`speed` endpoints.
- **Dummy Feed (`dummy_feed.py`, `routes/scenario.py`):** Replaced stub `/scenario/start` with live background execution for all 9 fault-injection/dummy presets plus `pause`/`resume`/`stop`/`reset`.
- **Replay & CSV (`replay.py`, `routes/replay_route.py`, `routes/runs.py`):** Implemented timestamp-ordered replay into isolated `REPLAY` source with `start`/`pause`/`resume`/`stop`/`reset`/`speed` + `matches_original_pct` verification, and UTF-8 CSV import (`RECORDED`) and export with per-line error reporting.

## 2. Files Created
- `transformer_system/backend/app/motor/` (config, YAML, database, 12 models, 5 schemas, validity, data_quality, physics, features, state_machine, protective, health, baseline, rules R1–R7 + persistence + overlap, alerting, ws, service, dummy_feed, simulation, replay, 15 route modules)
- `transformer_system/tests/motor/conftest.py`
- `transformer_system/tests/motor/test_motor_core.py`
- `transformer_system/tests/motor/test_motor_simulation_replay.py`

## 3. Files Modified
- `transformer_system/backend/requirements.txt` (added `sqlalchemy>=2.0.0`, `pyyaml>=6.0`)
- `transformer_system/backend/app/main.py` (mounted `motor_router` under `/api/v1` and `motor_ws_router`; added `ensure_motor_schema()` and `set_ws_event_loop()` in lifespan)

## 4. Existing Files Preserved
- All transformer detection modules (`layer1_rules.py`, `layer2_anomaly.py`, `layer3_engine.py`, `model_service.py`, `preprocessing.py`, `replay_engine.py`, `reporting.py`, `scenario_generator.py`, `scenario_validator.py`), transformer API routes, frozen `models/`, `transformer_monitoring.db` transformer tables/rows, and transformer tests preserved untouched.

## 5. Bugs Discovered & Fixed
1. **Spike Detection Lookup Bug (`validity.py`):** `spike_max_delta_per_s` was queried by `"ina219"` / `"ds18b20"` instead of `"current_mA"` / `"t_motor"`, silently disabling spike detection for 4 of 5 sensors. Fixed via `_RANGE_KEY_MAP`.
2. **Cross-Source Validity Contamination (`validity.py`):** Histories were keyed by `(motor_id, sensor)` instead of `(motor_id, source, sensor)`. Fixed.
3. **Protective Trip Counter Bug (`service.py`):** `max(0, casing_count - 1)` was always `0`, preventing consecutive trip latching. Fixed with persisted DB counters.
4. **Escalation Auto-Clear Flush Bug (`alerting.py`):** Under `autoflush=False`, clearing `RULE_CRITICAL` alerts was not visible to the subsequent `ESCALATION` query in the same call. Fixed with `db.flush()`.
5. **Constant-Current Simulation Flatline (`simulation.py`):** Constant simulated currents triggered `FLATLINE` after 5 ticks; added realistic `±4 mA` sensor jitter.

## 6. Tests Executed & Results
- **Transformer Regression Suite:** `pytest -v transformer_system\tests\test_*.py` -> **15 passed** in `12.04s`.
- **Motor Core & Simulation/Replay Suite:** `pytest -v transformer_system\tests\motor` -> **10 passed** in `9.17s`.

## 7. Known Limitations & Next Steps
- Frontend UI pages and ESP32 firmware are next (Phases 4 & 5).
- Physical hardware verification remains pending until an ESP32 node is attached.
