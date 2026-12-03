# Project Audit — Power Sentinal AI / Transformer Monitoring System

**Audit Date:** 2026-12-03  
**Workspace Root:** `d:\power-sentinal-ai`  
**Target Independent Application Root:** `d:\power-sentinal-ai\transformer_system`

---

## 1. Existing Repository Structure

Inspection of `d:\power-sentinal-ai` revealed three top-level directories (no `.git` repository at root):

```text
d:\power-sentinal-ai\
├── frontend\                          # Reference-only React 19 + Vite + Tailwind + Recharts + Three.js UI
│   ├── package.json                   # react 19.2.8, recharts 3.10.1, three 0.187.0, vite 8.3.0
│   ├── vite.config.js                 # Dev server port 3000, proxies /api and /ws -> localhost:8000
│   └── src\
│       ├── pages\                     # Home, Dashboard, LiveMonitoring, ThermalStress, AIAnomalyDetection,
│       │                              # PredictiveMaintenance, DataSimulation, AlertsReports, DevicesSensors,
│       │                              # ElNinoMonitor, Settings, motor/Monitor, motor/Rules
│       ├── components\                # charts/, cards/, gauges/, layout/, visualization/, alerts/
│       ├── context\                   # AuthContext, TransformerContext, SampleDataContext (hardcoded sample mode)
│       └── services\                  # api.js, websocket.js, motor_api.js, motor_ws.js
├── ml_training\                       # Legacy Colab Dense Autoencoder scripts (ETTm1 dataset)
│   ├── gridguard_autoencoder_training.ipynb
│   └── gridguard_colab_training.py
└── models\                            # Frozen production LSTM Autoencoder + legacy Dense Autoencoder + dataset
    ├── final_lstm_autoencoder.keras   # Frozen LSTM Autoencoder (811,759 bytes, Keras 3.13.2)
    ├── final_scaler.joblib            # Fitted sklearn StandardScaler (671 bytes, 3 features)
    ├── final_seasonal_temperature_baseline.json
    ├── final_model_metadata.json
    ├── final_metrics.json
    ├── final_split_manifest.json
    ├── final_test_results.csv         # 1,166 test windows with ground-truth inference outputs
    ├── transformer_3feature_cleaned.csv # Historical dataset (18,283 rows)
    ├── transformer_autoencoder.keras  # Legacy Dense Autoencoder (ETTm1, 7 features) - NOT used
    ├── scaler.pkl                     # Legacy ETTm1 scaler - NOT used
    ├── features.json                  # Legacy ETTm1 7 features - NOT used
    ├── threshold.json                 # Legacy ETTm1 threshold (0.08807) - NOT used
    ├── model_metadata.json            # Legacy ETTm1 metadata - NOT used
    └── sample_prediction.json         # Legacy sample output - NOT used
```

### Key Audit Finding: Two Distinct Model Generations in `models/` & `ml_training/`
- `ml_training/gridguard_colab_training.py` and `.ipynb` correspond to the **older ETTm1 Dense Autoencoder** (`transformer_autoencoder.keras`, 7 features: `HUFL, HULL, MUFL, MULL, LUFL, LULL, OT`, threshold `0.08807366`).
- The **frozen production LSTM Autoencoder** required for this project is stored in `models/` as `final_lstm_autoencoder.keras`, `final_scaler.joblib`, `final_seasonal_temperature_baseline.json`, `final_model_metadata.json`, `final_metrics.json`, `final_split_manifest.json`, and `final_test_results.csv`.

---

## 2. Available Datasets and Columns

### `models/transformer_3feature_cleaned.csv`
- **Row Count:** 18,283 rows (`2019-06-27 09:45:00` to `2020-04-14 00:30:00`).
- **Sampling Interval:** 15 minutes (`00:15:00` for 18,247 consecutive diffs; 35 timestamp gaps > 15 min exist across the series).
- **Exact Header in File:** `[' cleaDeviceTimeStamp', 'temperature', 'current', 'voltage']` (note the leading `' clea'` typo in column 0 header).
- **Data Quality Findings:**
  - `temperature`: 1 non-numeric malformed string at row 103 (`2019-07-01 12:15:00`, `"29.54.7.2666666666666667"`), 8 initial rows with `0.0` on `2019-06-27`. Valid numeric summary: min `0.0`, 1st pct `14.0`, median `27.0`, 95th pct `36.0`, 99th pct `41.0`, max `44.0` °C.
  - `current`: 0 nulls, min `0.0`, median `73.0`, 75th pct `103.0`, 90th pct `133.28`, 95th pct `148.50`, 99th pct `176.42`, max `224.10` A.
  - `voltage`: 1 NaN at row 103, min `112.6`, 1st pct `219.8`, 5th pct `225.0`, median `243.1`, 95th pct `253.8`, 99th pct `256.4`, max `261.2` V; 12 rows have `voltage < 180.0` V.
- **Note on Semantics:** `temperature` in `transformer_3feature_cleaned.csv` represents the ambient/measured site temperature used to compute `temperature_deviation = ambient - expected_temperature`. In the new system's raw schema (`timestamp, ambient, current, voltage`), `ambient` maps directly to this column.

### `models/final_test_results.csv`
- **Row Count:** 1,166 evaluated test windows (months `2, 4, 8, 10, 12`).
- **Columns:** `timestamp, window_start, window_end, raw_temperature, expected_temperature, temperature_deviation, current, voltage, temperature_error, current_error, voltage_error, reconstruction_error, anomaly_score, health_score, risk_level, is_anomaly, dominant_anomalous_signal, contains_extreme_voltage, seasonal_baseline_supported`.
- **Important Observation:** `current` and `voltage` columns in `final_test_results.csv` are window means across the 96 steps; `raw_temperature` is window max; `temperature_deviation` is the end-of-window deviation; `temperature_error`, `current_error`, `voltage_error` are per-feature MSE across the `(96, 3)` scaled tensor; `reconstruction_error` is the mean of those three feature MSEs.

---

## 3. Existing Model Artifacts and Locations

All frozen artifacts reside in `d:\power-sentinal-ai\models\` (read-only):

| Artifact | Purpose | Key Facts |
|---|---|---|
| `final_lstm_autoencoder.keras` | Frozen Keras 3.13.2 Sequential LSTM Autoencoder | Input `(None, 96, 3)`, `LSTM(64, return_sequences=True)` → `LSTM(32)` → `RepeatVector(96)` → `LSTM(32, return_sequences=True)` → `LSTM(64, return_sequences=True)` → `TimeDistributed(Dense(3))` |
| `final_scaler.joblib` | Fitted `StandardScaler` (sklearn 1.6.1) | Mean `[1.17221806, 80.64308767, 240.96289117]`, Scale `[4.23346947, 37.01970375, 9.11885729]` |
| `final_seasonal_temperature_baseline.json` | Monthly train temperature medians | Months `1,2,3,4,6,7,8,9,10,11,12`; fallback `overall_train_temperature_median = 27.0` if month missing or `valid_train_counts < 96` (note: month 5 is absent; month 6 has count=96) |
| `final_model_metadata.json` | Frozen spec & threshold | `threshold = 0.24316641199165895`, `window_size = 96`, `ai_features = ["temperature_deviation", "current", "voltage"]` |
| `final_metrics.json` | Train/Val/Test summary metrics | 1032 val windows, 1166 test windows, test anomaly count = 21 (`1.80%`), test mean error `0.08308` |
| `final_split_manifest.json` | Month-stratified blocked temporal holdout | Validation months `[1,3,7,9,11]`, Test months `[2,4,8,10,12]` |

---

## 4. Existing Preprocessing and Inference Logic

- No backend exists inside `d:\power-sentinal-ai\`.
- Frozen preprocessing specification deduced from `models/final_*`:
  1. Parse timestamp; sort chronologically; enforce strict 15-minute contiguous intervals (reset buffer on gaps `!= 15 min` or invalid/missing readings).
  2. For each observation `(timestamp, ambient, current, voltage)`, compute `expected_temperature` using calendar month lookup in `monthly_train_medians` (fallback `27.0` if month unsupported or count `< 96`).
  3. `temperature_deviation = ambient - expected_temperature`.
  4. Assemble `(96, 3)` matrix in exact feature order `["temperature_deviation", "current", "voltage"]` — never include `timestamp` as a feature, never duplicate rows to pad `< 96`.
  5. Apply `final_scaler.joblib` (`transform`) to produce scaled `(96, 3)`, reshape to `(1, 96, 3)` float32.
  6. Run `final_lstm_autoencoder.keras` prediction → `(1, 96, 3)` reconstruction.
  7. Compute per-feature MSE `mse_per_feature = mean((x - recon)^2, axis=0)` and overall `reconstruction_error = mean(mse_per_feature)`.
  8. Compare `reconstruction_error` against frozen threshold `0.24316641199165895`.
  9. `dominant_signal = ["temperature_deviation", "current", "voltage"][argmax(mse_per_feature)]`.

---

## 5. Existing Frontend Functionality Worth Referencing

The reference `frontend/` (React 19 + Vite + Tailwind + Recharts + Lucide) contains useful UX patterns:
- Clean multi-page navigation layout (`Sidebar` + `TopBar` + responsive content area).
- Recharts time-series charts with threshold `ReferenceLine` and custom tooltips.
- Dedicated pages for anomaly visualization (`AIAnomalyDetection.jsx`), simulation presets (`DataSimulation.jsx`), and alerts/reports (`AlertsReports.jsx`).

**Items explicitly NOT carried over (out of scope / problematic in reference UI):**
- Hardcoded `SampleDataContext.jsx` fake telemetry, fake reconstruction series, and client-side heuristic error formulas (`(t - 28)*0.0068 + ...`).
- `ElNinoMonitor.jsx` / `ThermalStress.jsx` weather/ENSO climate forecasting views.
- `MOTOR-01` / ESP32 motor rules (`motor/Monitor.jsx`, `motor/Rules.jsx`).
- Three.js decorative 3D models if they distract from clean engineering charts/timelines.

---

## 6. Missing Components (To Build under `transformer_system/`)

1. **Backend application (`transformer_system/backend/`)**: No backend exists in `d:\power-sentinal-ai\`. Must build modular FastAPI app, SQLite persistence, model loader/verifier, preprocessing pipeline, Layer 1 rule engine, Layer 2 LSTM Autoencoder wrapper, Layer 3 combined alert engine, scenario generator, validator, replay orchestrator, WebSocket streamer, and CSV report exporter.
2. **20 Prepared Simulation Scenarios (`transformer_system/simulation_data/prepared_scenarios/`)**: None exist; must be created from validated historical base windows / controlled modifications and fully validated.
3. **Custom Scenario Generator**: Interactive generator creating `>= 96` valid 15-min observations stored under `simulation_data/generated_scenarios/`.
4. **Independent React + TypeScript Frontend (`transformer_system/frontend/`)**: Clean engineering UI with all 9 required pages, WebSocket live updates, incremental charts, and zero fake frontend data.
5. **Automated Test Suite (`transformer_system/tests/`)** and **Documentation (`transformer_system/docs/`)** including `FINAL_PROJECT_REPORT.docx`.

---

## 7. Implementation Decisions

1. **Runtime Inference Backend for Frozen `.keras` on Windows ARM64:**
   - Environment inspection shows `Python 3.14.0rc3` (`win_arm64`). Standard `tensorflow` PyPI wheels are not published for `win_arm64` Python 3.14, whereas **`keras >= 3.13`** and **`h5py`** have native `win_arm64` wheels and Keras 3 natively supports `KERAS_BACKEND=numpy` (pure NumPy execution of the exact saved `Sequential` LSTM layers and `.weights.h5` from `final_lstm_autoencoder.keras`).
   - We will verify `KERAS_BACKEND=numpy` against all 1,166 rows of `final_test_results.csv` in Phase 2 to confirm exact numerical agreement (`max |diff| < 1e-5`).
2. **StandardScaler Version Compatibility:**
   - `final_scaler.joblib` was pickled with scikit-learn `1.6.1`, while local scikit-learn is `1.8.0`. We will verify in Phase 2 that unpickled `mean_` and `scale_` match exactly and test `transform()` produces identical scaled arrays.
3. **Layer 1 Threshold Derivation:**
   - Derived explicitly from `transformer_3feature_cleaned.csv` quantile statistics (documented in `DETECTION_LOGIC.md`) rather than invented nameplate ratings, and exposed via `Configuration` API/UI.
4. **Layer 3 Calibration:**
   - Calibrated strictly on validation-month windows (`[1, 3, 7, 9, 11]`) and tested on test-month windows (`[2, 4, 8, 10, 12]`) to produce `reports/layer3_combined_cal.csv`, `reports/layer3_combined_test.csv`, and `reports/layer3_summary.csv`.

---

## 8. Risks and Compatibility Considerations

- **Dataset Header/Row Anomaly:** `transformer_3feature_cleaned.csv` has a leading `' clea'` on the timestamp column header and one corrupted row (`2019-07-01 12:15:00`). Our historical scenario extractor must normalize column headers cleanly and exclude corrupted rows without modifying the read-only source file.
- **Timestamp Gaps:** Both historical data (35 gaps) and replayed sequences can contain gaps `!= 15 minutes`. Layer 1, Layer 2, and Layer 3 must all reset their active windows/counters cleanly across gaps rather than bridging them.
- **Concurrent Replay & Session Isolation:** Replay engine must enforce single active replay session lock (`asyncio.Lock`) and tag all DB records and CSV outputs with unique `session_id` + `case_id`.
