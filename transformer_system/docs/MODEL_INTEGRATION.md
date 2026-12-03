# Model Integration and Verification — Frozen LSTM Autoencoder

## 1. Frozen Model Specification

All model artifacts are loaded read-only from `d:\power-sentinal-ai\models\`:

| Parameter | Frozen Value |
|---|---|
| Model File | `final_lstm_autoencoder.keras` (Keras 3.13.2 Sequential) |
| Architecture | `Input(96, 3)` → `LSTM(64, seq=True)` → `LSTM(32)` → `RepeatVector(96)` → `LSTM(32, seq=True)` → `LSTM(64, seq=True)` → `TimeDistributed(Dense(3))` |
| Input Shape | `(96, 3)` |
| Sequence Length | 96 contiguous observations (24 hours at 15-minute intervals) |
| Feature Order | `["temperature_deviation", "current", "voltage"]` |
| Scaler | `final_scaler.joblib` (`StandardScaler`: mean `[1.17221806, 80.64308767, 240.96289117]`, scale `[4.23346947, 37.01970375, 9.11885729]`) |
| Seasonal Baseline | `final_seasonal_temperature_baseline.json` (monthly medians; fallback `27.0 °C` if month missing or `valid_train_counts < 96`) |
| Frozen Anomaly Threshold | `0.24316641199165895` (95th percentile of normal validation reconstruction error) |

---

## 2. Exact Preprocessing Pipeline

Implemented in `transformer_system/backend/app/preprocessing.py`:

1. **Raw Schema Validation:** Each incoming observation must supply valid finite values for `timestamp`, `ambient`, `current`, `voltage`.
2. **Timestamp Contiguity & Gap Handling:**
   - Timestamps are parsed as metadata and never passed as a 4th feature.
   - Consecutive intervals must equal exactly `15 minutes` (`900 seconds`).
   - Any timestamp gap (`!= 15 minutes`), non-ascending timestamp, or invalid/NaN value **resets the 96-step buffer**. No rows are ever duplicated or fabricated.
3. **Seasonal Baseline & Temperature Deviation:**
   - Lookup calendar month `m = timestamp.month` in `monthly_train_medians`.
   - If `m` is present and `valid_train_counts[m] >= 96`, `expected_temperature = monthly_train_medians[m]`; otherwise fallback to `overall_train_temperature_median = 27.0`.
   - Compute `temperature_deviation = ambient - expected_temperature`.
4. **Window Construction & Scaling:**
   - While `valid_count < 96`, inference is NOT run; Layer 2 returns `status = "insufficient_history"` and `"Collecting valid history: x/96"`.
   - Once 96 contiguous valid steps exist, assemble `(96, 3)` matrix in exact column order `["temperature_deviation", "current", "voltage"]`, transform with `final_scaler.joblib`, and cast to `(1, 96, 3)` `float32`.
5. **Reconstruction Error & Dominant Signal:**
   - Run forward pass through `final_lstm_autoencoder.keras` → reconstruction `(1, 96, 3)`.
   - `mse_per_feature = mean((x - recon)^2, axis=0)` → `[temperature_error, current_error, voltage_error]`.
   - `reconstruction_error = mean(mse_per_feature)`.
   - `is_anomaly = reconstruction_error >= 0.24316641199165895`.
   - `dominant_signal = ["temperature_deviation", "current", "voltage"][argmax(mse_per_feature)]`.

---

## 3. Runtime Execution Notes

- On platforms with TensorFlow, PyTorch, or JAX installed, `FrozenLSTMModelService` loads `final_lstm_autoencoder.keras` directly via `keras.saving.load_model`.
- On Windows ARM64 Python 3.14 (where TensorFlow/PyTorch/JAX wheels are unavailable and Keras 3's `numpy` backend eagerly imports `jax.math`), `FrozenLSTMModelService` loads the exact `config.json` architecture and `model.weights.h5` tensors directly from the `.keras` archive using `h5py` and executes the exact `float32` LSTM Autoencoder forward pass in NumPy.

---

## 4. Verification Results (`verify_model.py`)

Executed against the complete historical dataset (`models/transformer_3feature_cleaned.csv`), `models/final_split_manifest.json`, and `models/final_test_results.csv` on `2026-12-03`:

### Test Split Reproduction (Months `2, 4, 8, 10, 12`)
- **Saved test windows:** `1,166`
- **Freshly reproduced windows:** `1,166`
- **Matched `(window_start, window_end)` pairs:** `1,166 / 1,166`
- **Max `|reconstruction_error diff|`:** `0.0000001823` (`1.82 × 10^-7`)
- **Mean `|reconstruction_error diff|`:** `0.0000000261` (`2.61 × 10^-8`)
- **Max `|temperature_error diff|`:** `0.0000004042`
- **Max `|current_error diff|`:** `0.0000002120`
- **Max `|voltage_error diff|`:** `0.0000002583`
- **Anomaly classification agreement (`is_anomaly`):** `100.00%` (`1,166 / 1,166`)
- **Dominant signal agreement (`dominant_signal`):** `100.00%` (`1,166 / 1,166`)

### Validation Split Threshold Check (Months `1, 3, 7, 9, 11`)
- **Validation windows:** `1,032` (matches `final_metrics.json`: `1,032`)
- **Fresh validation mean MSE:** `0.0825042320` (saved: `0.0825042390`)
- **Fresh validation 95th percentile:** `0.2431663841` (frozen threshold: `0.2431664120`)

Verification confirms exact numerical fidelity within `float32` machine precision with zero modifications to weights, architecture, scaler, baseline, or threshold.
