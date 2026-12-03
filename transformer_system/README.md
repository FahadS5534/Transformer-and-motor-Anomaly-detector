# AI-Based Transformer Monitoring & Predictive Maintenance System

An interactive, full-stack transformer monitoring and predictive maintenance simulation platform built around the frozen **LSTM Autoencoder** (`models/final_lstm_autoencoder.keras`).

- **Live Frontend URL:** `http://localhost:5173/`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000` · `http://127.0.0.1:8000/docs`
- **WebSocket Stream:** `ws://127.0.0.1:8000/ws/replay`

> **Scope & Disclaimer:** This is a software-only simulation and replay demonstration using historical and controlled simulated sensor time series (`ambient`, `current`, `voltage`). It does not simulate transformer electrical physics, does not connect to physical IoT hardware, and its demonstration Layer 1 rule thresholds are derived from historical dataset quantiles rather than certified electrical nameplate limits.

---

## 1. Key Capabilities

1. **Frozen LSTM Autoencoder (Layer 2)**
   - Preserves `models/final_lstm_autoencoder.keras`, `models/final_scaler.joblib`, `models/final_seasonal_temperature_baseline.json`, and the frozen `0.24316641199165895` threshold read-only.
   - Enforces exact `(96, 3)` windowing (`temperature_deviation`, `current`, `voltage`) at 15-minute intervals (24 hours), resets buffers across timestamp gaps, and displays `Collecting valid history: x/96` until 96 contiguous valid steps accumulate.
2. **Independent Rule-Based Detection (Layer 1)**
   - Six configurable operational rules (`ambient_warning`, `ambient_critical`, `current_overload`, `current_critical`, `voltage_low`, `voltage_high`) with ON/OFF hysteresis, persistence counters, minimum hold, recovery logic, and timestamp-gap resets.
3. **Combined Alert Decision Engine (Layer 3)**
   - Fuses Layer 1 and Layer 2 using separate hysteresis thresholds (`tau_on`, `tau_off`), `n_enter` / `n_exit` persistence, minimum hold, and merge gap while preserving `RULE_BASED`, `AI_BASED`, and `COMBINED` alert sources.
4. **20 Prepared Scenarios + Custom Simulation Generator**
   - 20 validated CSV scenarios (`CASE_01`–`CASE_20`) across Groups A–D plus an interactive Custom Simulation generator (`SIMULATED` label, `>= 96` observations).
5. **Chronological Replay Engine & 9-Page React TypeScript UI**
   - Start, Pause, Resume, Stop, Reset, and speed controls (`1x`, `2x`, `5x`, `10x`, `Fast`) streaming live updates over WebSockets to incremental Recharts visualizations, SQLite persistence, and downloadable CSV reports.

---

## 2. Folder Structure

```text
power-sentinal-ai/
├── models/                               # Frozen read-only LSTM Autoencoder, scaler, baseline, dataset
├── ml_training/                          # Original reference training scripts (read-only)
├── frontend/                             # Original reference UI (read-only)
└── transformer_system/                   # Independent production application
    ├── backend/
    │   ├── app/
    │   │   ├── api/                      # REST & WebSocket routers
    │   │   ├── config.py                 # Frozen constants + mutable L1/L3/replay config
    │   │   ├── database.py               # SQLite persistence with session isolation
    │   │   ├── layer1_rules.py           # Independent rule engine
    │   │   ├── layer2_anomaly.py         # Frozen LSTM Autoencoder wrapper
    │   │   ├── layer3_engine.py          # Combined alert decision engine
    │   │   ├── main.py                   # FastAPI entrypoint
    │   │   ├── model_service.py          # Cross-platform .keras loader (TF/Torch/JAX or NumPy)
    │   │   ├── preprocessing.py          # Seasonal baseline lookup, gap reset, scaling
    │   │   ├── replay_engine.py          # Chronological replay & WebSocket broadcaster
    │   │   ├── reporting.py              # Batch pipeline runner & CSV exporters
    │   │   ├── scenario_generator.py     # 20 prepared scenarios + custom generator
    │   │   ├── scenario_validator.py     # Schema, interval, bounds & duplicate validator
    │   │   └── schemas.py                # Pydantic contracts
    │   ├── requirements.txt              # Cross-platform (x86_64 TensorFlow + ARM64 fallback)
    │   └── verify_model.py               # Reproduces all 1,166 saved test windows
    ├── frontend/                         # React 19 + TypeScript + Vite + Tailwind + Recharts
    ├── simulation_data/
    │   ├── prepared_scenarios/           # case_01..case_20 CSVs + manifest.json
    │   └── generated_scenarios/          # Custom SIMULATED CSVs
    ├── reports/                          # layer1_rule_events.csv, layer2_replay_scores.csv, layer3_*.csv
    ├── docs/                             # Audit, architecture, model, detection, API, testing, DOCX report
    └── tests/                            # Pytest suite (15 tests)
```

---

## 3. Setup & Running (x86_64 and ARM64)

### Prerequisites
- **x86_64 (Windows / Linux — recommended for native TensorFlow):** Python **3.10–3.12 (64-bit x86_64)** + Node.js **18+** (`20+` recommended).
- **Windows / Linux ARM64 (including Python 3.14):** Python **3.10+** + Node.js **18+** (uses the verified `_KerasArchiveNumpyRunner` automatically since TensorFlow wheels are not published for `win_arm64`).

> **Important when moving to an x86_64 machine:** Do not copy `backend/.venv/` or `frontend/node_modules/` across CPU architectures or operating systems. Create a fresh virtual environment and reinstall packages on the target machine.

### Step 1: Backend Setup & Startup (Port `8000`)

#### Windows (PowerShell — x86_64 or ARM64)
```powershell
cd transformer_system\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt

# Verify frozen model reproduction (1,166 test windows)
.\.venv\Scripts\python.exe verify_model.py

# Start FastAPI + WebSocket server
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

#### Linux / macOS (x86_64 or ARM64)
```bash
cd transformer_system/backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Verify frozen model reproduction (1,166 test windows)
python verify_model.py

# Start FastAPI + WebSocket server
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

> On x86_64 with Python `< 3.13`, `requirements.txt` automatically installs `tensorflow>=2.18.0,<2.20.0` via PEP 508 markers and [`model_service.py`](backend/app/model_service.py) loads `final_lstm_autoencoder.keras` natively via `keras.saving.load_model`. On ARM64 or Python `>= 3.13`, it falls back automatically to the verified NumPy `.keras` archive runner (`1.82e-7` max error difference vs TensorFlow).

### Step 2: Frontend Setup & Startup (`http://localhost:5173/`)

In a second terminal:
```powershell
cd transformer_system\frontend
npm install
npm run dev
```

Open **`http://localhost:5173/`** in your browser. Vite automatically proxies `/api/*` to `http://127.0.0.1:8000` and `/ws/*` to `ws://127.0.0.1:8000`.

For a production frontend build:
```powershell
cd transformer_system\frontend
npm run build
```

---

## 4. Frontend Pages (`http://localhost:5173/`)

1. **Overview Dashboard (`/`)** — Persisted KPI totals, detection source distribution (`RULE_BASED`, `AI_BASED`, `COMBINED`), recent alerts, and scenario quick-launch.
2. **Transformer Monitoring (`/monitoring`)** — Live ambient temperature, seasonal temperature deviation, current, voltage, dynamic trend charts, and active Layer 1/Layer 3 alerts.
3. **Scenario Laboratory (`/laboratory`)** — All 20 prepared scenarios + custom scenarios, Start/Pause/Resume/Stop/Reset, `1x`/`2x`/`5x`/`10x`/`Fast` speeds, incremental charts, `Collecting valid history: x/96` indicator, event timelines, and completion summary.
4. **Custom Simulation (`/custom-simulation`)** — Generate validated `>= 96` observation `SIMULATED` datasets from starting ambient, current, voltage, profile, and duration.
5. **AI Anomaly Detection (`/ai-anomaly`)** — Model status, `x/96` sequence readiness, actual reconstruction error vs `0.243166`, dominant signal breakdown, and timeline.
6. **Rule-Based Monitoring (`/rules`)** — Configured Layer 1 thresholds, hysteresis/persistence parameters, active rules, and rule event history.
7. **Combined Alerts (`/combined-alerts`)** — Filterable `RULE_BASED`, `AI_BASED`, and `COMBINED` events with start/end timestamps, durations, and triggered rules.
8. **Reports & Evaluation (`/reports`)** — Scenario-wise results across all 20 cases, historical calibration vs test split comparison, frozen model metrics, per-session exports, and CSV downloads.
9. **Configuration (`/configuration`)** — Editable Layer 1 thresholds, Layer 3 parameters, and replay preferences (frozen model & original threshold remain read-only).

---

## 5. Automated Testing

From the repository root (`power-sentinal-ai/`):

```powershell
# Run full backend & detection pipeline test suite (15 tests)
transformer_system\backend\.venv\Scripts\pytest.exe -v transformer_system\tests

# Typecheck & build frontend
cd transformer_system\frontend
npm run build
```

*(On Linux/macOS replace `transformer_system\backend\.venv\Scripts\pytest.exe` with `transformer_system/backend/.venv/bin/pytest`.)*

---

## 6. Documentation Index

- [`docs/PROJECT_AUDIT.md`](docs/PROJECT_AUDIT.md) — Existing repository, dataset, and artifact audit
- [`docs/PROJECT_ARCHITECTURE.md`](docs/PROJECT_ARCHITECTURE.md) — System & pipeline architecture
- [`docs/MODEL_INTEGRATION.md`](docs/MODEL_INTEGRATION.md) — Frozen LSTM preprocessing & 1,166-window verification
- [`docs/SCENARIO_GENERATION.md`](docs/SCENARIO_GENERATION.md) — 20 prepared scenarios & custom simulation design
- [`docs/DETECTION_LOGIC.md`](docs/DETECTION_LOGIC.md) — Layer 1/2/3 rules, hysteresis, and calibration
- [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) — REST & WebSocket contract reference
- [`docs/TESTING_REPORT.md`](docs/TESTING_REPORT.md) — Executed verification & test results
- [`docs/FINAL_PROJECT_REPORT.md`](docs/FINAL_PROJECT_REPORT.md) & [`docs/FINAL_PROJECT_REPORT.docx`](docs/FINAL_PROJECT_REPORT.docx) — Final technical report

---

## 7. Integrated Motor Monitoring & ESP32 IoT Module

In addition to the preserved Transformer Monitoring subsystem, `transformer_system/` includes the integrated **Motor Monitoring & ESP32 IoT** subsystem mounted under `/api/v1/motor/*`, `/api/v1/unified/overview`, and `/ws/motor`:

- **Motor Backend (`backend/app/motor/`):** Source-isolated (`LIVE`, `SIMULATION`, `DUMMY`, `RECORDED`, `REPLAY`) 5-sensor validation, 5-state machine (`OFF`, `STARTING`, `RUNNING`, `COOLING`, `SENSOR_ERROR` + watchdog), thermal physics & feature pipeline, DB-backed rolling baselines, stateful rules `R1`–`R7`, latched software protective trips, health score (`0–100`), deduplicated alerting, 6 documented simulation scenarios (`NORMAL`, `HIGH_TEMPERATURE`, `VERY_HIGH_TEMPERATURE`, `HIGH_LOAD`, `ABNORMAL_HEATING`, `COOLING_PROBLEM`), chronological replay, and CSV import/export.
- **ESP32 Firmware (`iot/esp32_motor_monitor/`):** PlatformIO/Arduino C++ project for ESP32 DevKit V1 + DHT22 + DS18B20 + INA219 (**0–26 V DC only — never 230 V AC mains**) + SW-420, plus `esp32_simulator.py` for hardware-free testing.
- **Unified Frontend (`frontend/src/modules/motor/`):** Motor Dashboard (`/motor`), Live Monitoring (`/motor/live`), Motor Health (`/motor/health`), Rules (`/motor/rules`), Alerts (`/motor/alerts`), Simulation Lab (`/motor/simulation`), Replay & CSV (`/motor/replay`), History & Baselines (`/motor/history`), and ESP32 Device Management (`/system/devices`), plus Unified Overview (`/`).
- **Motor Documentation:**
  - [`docs/MOTOR_INTEGRATION_AUDIT.md`](docs/MOTOR_INTEGRATION_AUDIT.md)
  - [`docs/MOTOR_IOT_SETUP.md`](docs/MOTOR_IOT_SETUP.md)
  - [`docs/MOTOR_HARDWARE_WIRING.md`](docs/MOTOR_HARDWARE_WIRING.md)
  - [`docs/MOTOR_API_DOCUMENTATION.md`](docs/MOTOR_API_DOCUMENTATION.md)
  - [`docs/MOTOR_RULES_REFERENCE.md`](docs/MOTOR_RULES_REFERENCE.md)
  - [`docs/DATABASE_DOCUMENTATION.md`](docs/DATABASE_DOCUMENTATION.md)
  - [`docs/TRANSFORMER_REGRESSION_VERIFICATION.md`](docs/TRANSFORMER_REGRESSION_VERIFICATION.md)
  - [`docs/FINAL_IMPLEMENTATION_REPORT.md`](docs/FINAL_IMPLEMENTATION_REPORT.md)
