# Changelog — Transformer & Motor Monitoring System

All notable changes for the Motor Monitoring & ESP32 IoT integration into `transformer_system` are recorded in this file.

## [Unreleased]

### Phase 4, 5, 6 & 7 — Unified Frontend, ESP32 IoT, End-to-End Testing & Docs (2026-12-03)
- Extended `transformer_system/frontend/` with `MotorContext`, `motorApi`, `MotorSourceBanner`, `OverviewPage` unified summary, grouped `Layout` navigation, and 9 Motor/IoT pages (`MotorDashboardPage`, `MotorLivePage`, `MotorHealthPage`, `MotorRulesPage`, `MotorAlertsPage`, `MotorSimulationPage`, `MotorReplayPage`, `MotorHistoryPage`, `DeviceManagementPage`).
- Created complete ESP32 firmware project (`iot/esp32_motor_monitor/`) with DHT22, DS18B20, INA219 (low-voltage DC), SW-420 interrupt counter, Wi-Fi backoff, NTP UTC, bounded offline FIFO queue, `config.example.h`, and `esp32_simulator.py`.
- Added IoT device heartbeat/auth tracking (`/api/v1/motor/devices*`) and verified `tests/iot/test_iot_pipeline.py` and `tests/integration/test_unified_system.py`.
- Verified 29/29 pytest tests pass, `verify_model.py` passes (1,166/1,166), and `npm run build` passes.
- Completed regression, IoT, hardware wiring, API, rules, database, phase (`.md` + `.docx`), and final implementation reports.

### Phase 2 & 3 — Motor Backend, Simulation, Replay & CSV Integration (2026-12-03)
- Integrated complete `backend/app/motor/` module into `app/main.py` under `/api/v1/motor/*`, `/api/v1/unified/overview`, `/ws/motor`, and `/ws/motor/{motor_id}/state` using shared SQLite (`transformer_monitoring.db`) with isolated `motor_*` tables.
- Completed sensor validation (`NAN`, `OUT_OF_RANGE`, `FLATLINE`, `SPIKE` fix, duplicate/out-of-order timestamps, source isolation), state machine (`OFF`, `STARTING`, `RUNNING`, `COOLING`, `SENSOR_ERROR` + watchdog + timers), feature/physics pipeline (`tau_s` $R^2$ check, `vibration_rate_per_min`, `cycle_count_abnormal`, rolling/lifetime `degree_minutes`, `residual_K`, EWMA, CUSUM), DB-backed rolling baselines, rules R1–R7 with persistence, protective trip consecutive counters/latch/safe-reset, and alert auto-clear/escalation.
- Implemented all 6 documented motor simulation scenarios (`NORMAL`, `HIGH_TEMPERATURE`, `VERY_HIGH_TEMPERATURE`, `HIGH_LOAD`, `ABNORMAL_HEATING`, `COOLING_PROBLEM`) + 9 dummy fault-injection presets with start/pause/resume/stop/reset/speed, timestamp-ordered replay, and CSV import/export.
- Verified 15/15 transformer tests and 10/10 new motor backend & simulation/replay tests pass.

### Phase 1 — Repository Audit & Integration Plan (2026-12-03)
- Audited existing `transformer_system` backend, frontend, database (`transformer_monitoring.db`), frozen LSTM Autoencoder pipeline, and 15 baseline tests (15/15 passing).
- Audited provided Motor module (`C:\Users\fahad\Downloads\motor\motor\`) and identified missing/incomplete components (R1 baseline, R4 physics residual, R5/R6/R7 state persistence, protective-trip counter bug, source-isolated validity history, scenario execution, replay controls, ESP32 firmware, device status tracking, and INA219 vs 230 V safety discrepancy).
- Created `docs/MOTOR_INTEGRATION_AUDIT.md`, `docs/CHANGELOG.md`, and `docs/phases/phase_01_audit.{md,docx}`.
