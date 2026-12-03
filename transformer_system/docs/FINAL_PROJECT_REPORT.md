# Final Project Report — AI-Based Transformer Monitoring & Predictive Maintenance System

## 1. Project Objective
This system delivers an interactive, software-only transformer monitoring and predictive maintenance simulation platform built around the existing frozen **LSTM Autoencoder** (`models/final_lstm_autoencoder.keras`). It monitors transformer sensor sequences (`ambient`, `current`, `voltage`), computes seasonal `temperature_deviation`, runs independent rule-based detection (Layer 1) alongside AI reconstruction-error anomaly detection (Layer 2), fuses both into a unified alert engine (Layer 3), provides 20 prepared controlled scenarios plus a custom simulation generator, replays data chronologically over WebSockets with live dynamic charts, persists sessions in SQLite, and exports downloadable CSV reports.

---

## 2. System Architecture
The independent application under `transformer_system/` separates responsibilities cleanly:
- **Backend (`transformer_system/backend/`):** FastAPI REST & WebSocket server, read-only model loader (`model_service.py`), exact seasonal baseline & 96-step preprocessor (`preprocessing.py`), Layer 1 (`layer1_rules.py`), Layer 2 (`layer2_anomaly.py`), Layer 3 (`layer3_engine.py`), scenario generator & validator (`scenario_generator.py`, `scenario_validator.py`), chronological replay orchestrator (`replay_engine.py`), SQLite persistence (`database.py`), and CSV report exporter (`reporting.py`).
- **Frontend (`transformer_system/frontend/`):** React 19 + TypeScript + Vite + Tailwind CSS + Recharts engineering console with 9 dedicated pages (`Overview`, `Monitoring`, `Scenario Laboratory`, `Custom Simulation`, `AI Anomaly Detection`, `Rule-Based Monitoring`, `Combined Alerts`, `Reports & Evaluation`, and `Configuration`).
- **Simulation Data (`transformer_system/simulation_data/`):** 20 validated prepared CSVs (`prepared_scenarios/`) and user-created `SIMULATED` CSVs (`generated_scenarios/`).
- **Reports (`transformer_system/reports/`):** `layer1_rule_events.csv`, `layer2_replay_scores.csv`, `layer3_combined_cal.csv`, `layer3_combined_test.csv`, `layer3_summary.csv`.

---

## 3. Dataset Inspection
`models/transformer_3feature_cleaned.csv` contains 18,283 rows (`2019-06-27 09:45:00` to `2020-04-14 00:30:00`) at 15-minute intervals (18,247 consecutive 15-minute diffs, 35 gaps > 15 min). Inspection uncovered a header typo (`' cleaDeviceTimeStamp'`) and one malformed row (`2019-07-01 12:15:00`), both handled defensively by the loader without altering the original file. Empirical quantiles: ambient temperature median `27.0 °C` (95th `36.0 °C`, 99th `41.0 °C`), current median `73.0 A` (95th `148.5 A`, 99th `176.4 A`), voltage median `243.1 V` (1st `219.8 V`, 95th `253.8 V`, 99th `256.4 V`).

---

## 4. Scenario Generation
- **20 Prepared Scenarios:** Anchored to a verified 48-hour contiguous normal historical segment (`2019-10-24 15:45:00` to `2019-10-26 15:30:00`, 192 steps = 97 model windows). `CASE_01` is unmodified historical data; `CASE_02`–`CASE_20` apply documented, smooth cosine-window perturbations across Groups A–D (temperature, current/voltage, combined, and complex multi-signal scenarios).
- **Custom Simulation Generator:** Generates `>= 96` non-duplicate 15-minute observations from starting ambient, current, voltage, profile, and duration (`24–168 h`), tagged `SIMULATED` and stored separately.
- Every CSV is validated for schema, chronological ordering, 15-min intervals, numeric bounds, non-duplication, and 96-step preprocessing readiness.

---

## 5. Model Integration & Verification
The frozen LSTM Autoencoder (`(96, 3)`, features `["temperature_deviation", "current", "voltage"]`, threshold `0.24316641199165895`) was integrated read-only with exact monthly baseline lookup (`final_seasonal_temperature_baseline.json`) and `StandardScaler` (`final_scaler.joblib`).
Verification against `models/final_test_results.csv` reproduced all `1,166 / 1,166` test windows with max `|reconstruction_error diff| = 1.82e-7`, `100.00%` anomaly classification match, and `100.00%` dominant signal match. Before 96 contiguous valid steps exist (or after any timestamp gap), Layer 2 returns `insufficient_history` (`Collecting valid history: x/96`) and suppresses AI anomaly decisions.

---

## 6. Three-Layer Detection System & Results
- **Layer 1:** Six independent rules (`ambient_warning`, `ambient_critical`, `current_overload`, `current_critical`, `voltage_low`, `voltage_high`) with ON/OFF hysteresis, persistence (`2`), hold (`2–3`), recovery (`2`), and gap resets.
- **Layer 2:** Frozen LSTM Autoencoder outputting genuine MSE reconstruction error, threshold comparison, and `dominant_signal`.
- **Layer 3:** Calibrated on validation months (`[1, 3, 7, 9, 11]`, 1,032 windows → 16 alerts) and evaluated on test months (`[2, 4, 8, 10, 12]`, 1,166 windows → 24 alerts) with `tau_on = 0.24316641199165895`, `tau_off = 0.19453312959332716`, `n_enter = 2`, `n_exit = 2`, `min_hold_steps = 3`, `merge_gap_steps = 2`.
- Across the 20 prepared scenarios: `CASE_01` (Normal) produced `0` rule events, `0` AI anomalies, and `0` alerts (`max MSE = 0.0650`); `CASE_02` produced `AI_BASED` only; `CASE_06` produced `RULE_BASED` only; severe/combined scenarios (`CASE_03–05`, `CASE_07–20`) produced `COMBINED` alerts up to `max MSE = 8.2958` on `CASE_20`.

---

## 7. Frontend & Backend Functionality
- **Backend:** Modular FastAPI service with WebSocket `/ws/replay` streaming, single-session concurrency lock, Start/Pause/Resume/Stop/Reset/Speed (`1x, 2x, 5x, 10x, Fast`), SQLite session isolation, configuration guardrails (immutable frozen AI threshold), and CSV downloads.
- **Frontend:** 9 TypeScript React pages with incremental Recharts visualizations, live WebSocket synchronization, explicit `Collecting valid history: x/96` indicators, and clear separation of frozen model metrics from simulated scenario results.

---

## 8. Testing
- **Frozen Model Verification (`verify_model.py`):** Passed (`1,166 / 1,166` test windows, max diff `1.82e-7`).
- **Backend & Pipeline Pytest (`15` tests):** All `15 / 15` passed covering model integration, Layer 1/2/3 state machines, all 20 scenarios, custom generator, REST API, WebSocket replay controls, and SQLite persistence.
- **Frontend Typecheck & Vite Build (`tsc -b && vite build`):** Passed cleanly.

---

## 9. Limitations & Future Improvements
- **Limitations:** Software-only simulation without real electrical transformer physics or live SCADA/IoT hardware; historical dataset lacks ground-truth fault labels (reconstruction anomaly rate is not failure probability); Windows ARM64 Python 3.14 lacks TensorFlow wheels so model inference executes the exact `.keras` HDF5 weights via NumPy (`1.82e-7` verified parity).
- **Future Improvements:** Add live MQTT/OPC-UA ingestion adapter when physical sensors are available; add automated browser UI end-to-end tests (Playwright); add multi-transformer concurrent fleet view.
