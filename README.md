# GridGuard AI — Transformer & Motor Anomaly Detection + ESP32 IoT Platform

A unified full-stack predictive maintenance and anomaly detection platform combining **Transformer Monitoring** (3-layer rule + frozen LSTM Autoencoder detection) and **Motor Monitoring + ESP32 IoT** (5-sensor acquisition, state machine, thermal physics, R1–R7 rules, health scoring, latched software protective trips, simulation, replay, and CSV workflows) inside a single FastAPI + SQLite + React 19 application.

- **Primary Application Directory:** [`transformer_system/`](transformer_system/)
- **Live Frontend URL (dev):** `http://localhost:5173/`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000` · `http://127.0.0.1:8000/docs`
- **WebSocket Streams:** `/ws/replay` (Transformer) · `/ws/motor` & `/ws/motor/{motor_id}/state` (Motor)

---

## 1. System Architecture

```text
power-sentinal-ai/
├── models/                                     # Frozen LSTM Autoencoder, scaler, seasonal baseline, test splits (read-only)
├── ml_training/                                # Reference training notebook & script (read-only)
├── frontend/                                   # Original reference UI (read-only)
└── transformer_system/                         # Unified Production Application
    ├── backend/
    │   ├── app/
    │   │   ├── main.py                         # Unified FastAPI entrypoint (Transformer + Motor routers & WS)
    │   │   ├── config.py                       # Frozen transformer constants & Layer 1/3 config
    │   │   ├── database.py                     # Transformer SQLite persistence (6 preserved tables)
    │   │   ├── layer1_rules.py                 # Transformer Layer 1 independent rules (6 rules)
    │   │   ├── layer2_anomaly.py               # Transformer Layer 2 frozen LSTM Autoencoder wrapper
    │   │   ├── layer3_engine.py                # Transformer Layer 3 combined alert fusion
    │   │   ├── model_service.py                # Cross-platform .keras loader (TF / NumPy archive fallback)
    │   │   ├── preprocessing.py                # Monthly baseline subtraction & (96, 3) windowing
    │   │   ├── replay_engine.py                # Transformer chronological replay orchestrator
    │   │   ├── scenario_generator.py           # 20 prepared + custom transformer scenarios
    │   │   ├── reporting.py                    # Transformer batch evaluation & CSV exporters
    │   │   ├── api/                            # Transformer REST & WebSocket routers
    │   │   └── motor/                          # Integrated Motor & ESP32 IoT subsystem
    │   │       ├── motor_config.yaml           # Single source of truth for Motor thresholds, weights & profiles
    │   │       ├── config.py                   # Typed YAML loader with startup invariant checks
    │   │       ├── database.py                 # SQLAlchemy engine & additive motor_* schema init
    │   │       ├── models/                     # 12 isolated motor_* SQLAlchemy tables
    │   │       ├── schemas/                    # Strict Pydantic v2 contracts
    │   │       ├── validity.py                 # Source-isolated 5-sensor NAN/Range/Flatline/Spike validation
    │   │       ├── state_machine.py            # OFF, STARTING, RUNNING, COOLING, SENSOR_ERROR + watchdog
    │   │       ├── features.py                 # Medians, EMA, power, OLS slope, tau_s (R²>=0.80), deg-min, cycles
    │   │       ├── physics.py                  # Steady/transient thermal model, residual, EWMA, CUSUM
    │   │       ├── baseline.py                 # DB-backed rolling baselines (window=500, min=30)
    │   │       ├── rules/                      # R1–R7 evaluators, overlap & stateful persistence (2/3/5)
    │   │       ├── protective.py               # Consecutive trip counters, latching & 30s safe reset
    │   │       ├── health.py                   # Weighted 0–100 health score & 5 bands + explanations
    │   │       ├── alerting.py                 # Deduplication, hit-history evidence, auto-clear & escalation
    │   │       ├── simulation.py               # 6 documented motor scenarios with live controls
    │   │       ├── dummy_feed.py               # 9 fault-injection / dummy presets
    │   │       ├── replay.py                   # Timestamp-ordered REPLAY engine with state snapshots
    │   │       ├── ws.py                       # Channel-isolated Motor WebSockets
    │   │       ├── service.py                  # Unified MotorService.process_ingest pipeline
    │   │       └── routes/                     # 15 Motor & IoT REST router modules (/api/v1/motor/*)
    │   └── requirements.txt
    ├── frontend/                               # React 19 + TypeScript + Vite 6 + Tailwind CSS v4 + Recharts
    │   └── src/
    │       ├── pages/                          # Unified Overview + 8 Transformer Monitoring pages
    │       ├── modules/motor/                  # 9 Motor Monitoring & ESP32 Device Management pages
    │       ├── context/                        # ReplayContext (Transformer) + MotorContext (Motor)
    │       └── services/                       # Typed REST & WebSocket clients
    ├── iot/esp32_motor_monitor/                # PlatformIO/Arduino ESP32 firmware + Python simulator
    ├── simulation_data/                        # 20 prepared Transformer CSVs + Motor sample CSV
    ├── reports/                                # Transformer Layer 1/2/3 CSV reports
    ├── docs/                                   # Audits, architecture, API, wiring, rules, phases (.md & .docx)
    └── tests/                                  # 29 automated pytest checks (TX, Motor, IoT, Integration)
```

---

## 2. Module Capabilities

### A. Transformer Monitoring Module (Preserved Frozen Pipeline)
- **Frozen Layer 2 LSTM Autoencoder (`models/final_lstm_autoencoder.keras`):**
  - Feature order: `["temperature_deviation", "current", "voltage"]`
  - Window shape: `(96, 3)` at `15-minute` sampling intervals (`24 hours` contiguous history)
  - Decision threshold: `0.24316641199165895` (read-only)
  - Cross-platform runtime: Uses native TensorFlow/Keras on `x86_64` Python `< 3.13`, and automatically switches to the verified NumPy `.keras` archive runner (`1.82e-7` max MSE diff across all `1,166` test windows) on `ARM64` or Python `>= 3.13`.
- **Layer 1 Rule Engine:** 6 hysteresis/persistence rules (`ambient_warning`, `ambient_critical`, `current_overload`, `current_critical`, `voltage_low`, `voltage_high`) with timestamp-gap resets.
- **Layer 3 Combined Alert Decision Engine:** Fuses Layer 1 and Layer 2 into `RULE_BASED`, `AI_BASED`, and `COMBINED` events with `tau_on`/`tau_off`, `n_enter`/`n_exit`, minimum hold, and merge-gap logic.
- **20 Prepared Scenarios & Custom Generator:** Validated `CASE_01`–`CASE_20` datasets plus custom `SIMULATED` scenario generation, chronological replay (`1x`–`Fast`), and downloadable CSV evaluation reports.

### B. Motor Monitoring & ESP32 IoT Module
- **Strict Source Isolation:** Independently tracks `LIVE`, `SIMULATION`, `REPLAY`, `RECORDED`, and `DUMMY` streams across validity histories, runtime state, rolling baselines, rules, protective trips, and alerts. Synthetic data never contaminates `LIVE` state.
- **5-Sensor Hardware Validation:** Validates `DHT22` (ambient temperature & humidity), `DS18B20` (casing temperature, rejecting `-127.0 °C` and `85.0 °C` disconnect/reset markers), `INA219` (voltage, current, power), and `SW-420` (vibration event count) for `NAN`, `OUT_OF_RANGE`, `FLATLINE`, `SPIKE`, `DUPLICATE_TIMESTAMP` (`422`), and `OUT_OF_ORDER_TIMESTAMP` (`422`). Data Quality (`valid / 5 * 100%`) is tracked separately from Health Score.
- **5-State Motor State Machine:** `OFF`, `STARTING`, `RUNNING`, `COOLING`, `SENSOR_ERROR` with configurable hysteresis timers (`starting_min_s`, `starting_watchdog_s` emitting `STARTUP_WATCHDOG`, `stop_s`, `off_s`, `sensor_error_clear_good_s`) and timestamp-gap recovery.
- **Engineered Features & Thermal Physics:** Medians (`t_amb`, `humidity`), EMA (`t_motor`), moving means (`current_mA`, `voltage_V`), derived/device power consistency check (`5%`), `vibration_rate_per_min`, OLS rise rate (`300 s`, `>= 30` samples), exponential cooling `tau_s` fit with $R^2 \ge 0.80$ verification, abnormal thermal cycle counting (`cycle_count_abnormal`), gap-safe rolling (`60 min`) and lifetime `degree_minutes`, plus steady-state thermal residual (`residual_K`), EWMA, and CUSUM.
- **7 Motor Rules (`R1`–`R7`) & Health Score:**
  - `R1`: High Ambient Temperature (with DB-backed rolling baseline; `LIVE` collects real samples without fabrication)
  - `R2`: High Load + High Ambient (skipped during `STARTING`; suppresses `R1` overlap deduction)
  - `R3`: Abnormal Temperature Rise Rate
  - `R4`: Excess Temperature Under Normal Load (evaluates physics residual only inside nominal `±10%` load/ambient bands)
  - `R5`: Slow Cooling (`tau_s / baseline_tau_s` evaluated only in `COOLING`)
  - `R6`: Repeated Abnormal Thermal Cycles
  - `R7`: Cumulative Thermal Stress (`degree_minutes_window`)
  - Persistence (`persistence_warn_n=2`, `persistence_crit_n=3`, `clear_n=5`) preserves counters across `SKIPPED`/`UNAVAILABLE`.
  - Health bands: `Healthy [85–100]`, `Good [70–85)`, `Degraded [50–70)`, `Poor [25–50)`, `Critical [0–25)`.
- **Latched Software Protective Trip:** Consecutive casing (`>= 85 °C` for `3` readings) and overcurrent (`>= 1.5x` rated for `2` readings) trip counters latch `PROTECTIVE_TRIP`, override Health to `0.0 (Critical)`, log `motor_protective_trips`, and require `30 s` below thresholds with `>= 3` valid sensors before reset. *(Diagnostic software indicator only — not certified hardware electrical protection.)*
- **6 Documented Motor Scenarios & Replay:** `NORMAL`, `HIGH_TEMPERATURE`, `VERY_HIGH_TEMPERATURE`, `HIGH_LOAD`, `ABNORMAL_HEATING`, and `COOLING_PROBLEM` with configurable parameters, `Start`/`Pause`/`Resume`/`Stop`/`Reset`/`Speed` controls, chronological `REPLAY`, and UTF-8 CSV import/export.

### C. Hardware Electrical Safety Notice (INA219 vs 230 V AC)
> **CRITICAL SAFETY WARNING:** The **INA219** sensor module is rated strictly for **low-voltage DC (0–26 V DC)**. **NEVER** connect an INA219 directly to 230 V AC mains.
> - Use `dc_bench_12v` or `dc_bench_24v` profiles for low-voltage DC bench motors with INA219.
> - For `ac_isolated_230v` motors, use galvanically isolated AC current/voltage transducers (`SCT-013` / `ZMPT101B` with proper mains isolation) — see [`transformer_system/docs/MOTOR_HARDWARE_WIRING.md`](transformer_system/docs/MOTOR_HARDWARE_WIRING.md).

---

## 3. Quick Start (Windows, Linux & macOS · x86_64 & ARM64)

### 1. Backend Setup & Startup (Port `8000`)

#### Windows (PowerShell)
```powershell
cd transformer_system\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt

# Verify frozen Transformer LSTM Autoencoder reproduction (1,166 test windows)
.\.venv\Scripts\python.exe verify_model.py

# Start unified Transformer + Motor FastAPI & WebSocket server
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```

#### Linux / macOS
```bash
cd transformer_system/backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python verify_model.py
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Frontend Setup & Startup (`http://localhost:5173/`)

In a second terminal:
```bash
cd transformer_system/frontend
npm install
npm run dev
```

Vite automatically proxies `/api/*` to `http://127.0.0.1:8000` and `/ws/*` to `ws://127.0.0.1:8000`.

### 3. ESP32 Firmware & Hardware-Free IoT Simulator

- **Flash real ESP32:** Copy `transformer_system/iot/esp32_motor_monitor/include/config.example.h` to `config.h`, configure your 2.4 GHz Wi-Fi & server URL (never commit `config.h`), and run `pio run --target upload` inside `transformer_system/iot/esp32_motor_monitor/`.
- **Run hardware-free ESP32 simulator:**
  ```powershell
  cd transformer_system\iot\esp32_motor_monitor
  ..\..\backend\.venv\Scripts\python.exe esp32_simulator.py --count 20 --interval 1.5
  ```

---

## 4. Automated Testing & Verification

From the repository root:

```powershell
# Run full unified test suite (29 tests: Transformer, Motor, Simulation/Replay, IoT, Integration)
transformer_system\backend\.venv\Scripts\pytest.exe -v transformer_system\tests

# Typecheck & build frontend production bundle
cd transformer_system\frontend
npm run build
```

Verified results:
- **Pytest:** `29 passed` (`15` Transformer regression, `8` Motor core, `2` Motor simulation/replay/CSV, `3` ESP32 IoT pipeline, `1` unified coexistence).
- **Frozen Model Check (`verify_model.py`):** `1,166 / 1,166` windows matched (`100.00%`, max diff `1.82e-7`).
- **Frontend Build (`tsc -b && vite build`):** Passed (`2082` modules transformed).

---

## 5. Documentation Index

| Document | Description |
|---|---|
| [`transformer_system/docs/FINAL_IMPLEMENTATION_REPORT.md`](transformer_system/docs/FINAL_IMPLEMENTATION_REPORT.md) | Complete system integration summary & acceptance verification |
| [`transformer_system/docs/MOTOR_INTEGRATION_AUDIT.md`](transformer_system/docs/MOTOR_INTEGRATION_AUDIT.md) | Pre-integration audit of both codebases, gaps & risk analysis |
| [`transformer_system/docs/TRANSFORMER_REGRESSION_VERIFICATION.md`](transformer_system/docs/TRANSFORMER_REGRESSION_VERIFICATION.md) | Before/after Transformer regression & frozen model verification |
| [`transformer_system/docs/MOTOR_API_DOCUMENTATION.md`](transformer_system/docs/MOTOR_API_DOCUMENTATION.md) | Complete Motor & Unified REST + WebSocket API reference |
| [`transformer_system/docs/MOTOR_RULES_REFERENCE.md`](transformer_system/docs/MOTOR_RULES_REFERENCE.md) | Rules R1–R7, state machine, protective trip & health formulas |
| [`transformer_system/docs/MOTOR_IOT_SETUP.md`](transformer_system/docs/MOTOR_IOT_SETUP.md) | ESP32 firmware setup, device auth, offline buffering & simulator |
| [`transformer_system/docs/MOTOR_HARDWARE_WIRING.md`](transformer_system/docs/MOTOR_HARDWARE_WIRING.md) | ESP32 GPIO pinout, pull-up resistors & INA219 electrical safety |
| [`transformer_system/docs/DATABASE_DOCUMENTATION.md`](transformer_system/docs/DATABASE_DOCUMENTATION.md) | Preserved Transformer tables & integrated `motor_*` SQLite schema |
| [`transformer_system/docs/CHANGELOG.md`](transformer_system/docs/CHANGELOG.md) | Phase-by-phase changelog |
| [`transformer_system/docs/phases/`](transformer_system/docs/phases/) | Detailed Phase 01–05 reports in both Markdown and DOCX |
