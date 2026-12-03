# Detection Logic & Calibration Documentation

## 1. Three-Layer Architecture Overview

1. **Layer 1 (Rule-Based Detection):** Independent threshold, hysteresis, persistence, hold, and recovery rules operating directly on raw `(timestamp, ambient, current, voltage)`. Works even if AI inference is disabled or before 96 observations accumulate.
2. **Layer 2 (Frozen LSTM Autoencoder):** Multivariate temporal sequence anomaly detector requiring 96 contiguous 15-minute observations `(temperature_deviation, current, voltage)` compared against frozen threshold `0.24316641199165895`.
3. **Layer 3 (Combined Alert Decision Engine):** Stateful event fusion engine consuming Layer 1 active rules and Layer 2 reconstruction errors with separate Layer 3 thresholds (`tau_on`, `tau_off`), entry/exit persistence (`n_enter`, `n_exit`), minimum hold, merge gap, and source classification (`RULE_BASED`, `AI_BASED`, `COMBINED`).

---

## 2. Layer 1 Rules & Dataset-Derived Thresholds

Thresholds are derived from empirical quantiles of `models/transformer_3feature_cleaned.csv` (18,283 rows) as demonstration monitoring thresholds (not certified electrical nameplate limits):

| Rule ID | Metric | Dataset Quantile Basis | ON Threshold | OFF Threshold | Persistence | Min Hold | Recovery | Severity |
|---|---|---|---|---|---|---|---|---|
| `ambient_warning` | Ambient Temp | ~95th pct (`36.0 °C`) | `>= 36.0 °C` | `<= 34.0 °C` | 2 steps | 2 steps | 2 steps | `WARNING` |
| `ambient_critical` | Ambient Temp | ~98.5th pct (`40.0 °C`) | `>= 40.0 °C` | `<= 38.0 °C` | 2 steps | 3 steps | 2 steps | `CRITICAL` |
| `current_overload` | Current | ~95th pct (`148.5 A`) | `>= 145.0 A` | `<= 135.0 A` | 2 steps | 2 steps | 2 steps | `WARNING` |
| `current_critical` | Current | ~99th pct (`176.4 A`) | `>= 175.0 A` | `<= 165.0 A` | 2 steps | 3 steps | 2 steps | `CRITICAL` |
| `voltage_low` | Voltage | ~1st pct (`219.8 V`) | `<= 220.0 V` | `>= 224.0 V` | 2 steps | 2 steps | 2 steps | `HIGH` |
| `voltage_high` | Voltage | ~97th pct (`255.0 V`) | `>= 255.0 V` | `<= 252.0 V` | 2 steps | 2 steps | 2 steps | `HIGH` |

**Timestamp Gap Behavior:** Any step where `dt != 15 min` or numeric fields are invalid closes all open Layer 1 events at the previous valid timestamp (`closed_reason = "timestamp_gap_reset"`) and resets all pending and recovery counters.

---

## 3. Layer 2: Frozen LSTM Autoencoder

- **Model Readiness Gate:** If valid contiguous observations `< 96`, Layer 2 returns `status = "insufficient_history"` (`Collecting valid history: x/96`) with `reconstruction_error = None` and `is_anomaly = None`.
- **Frozen Threshold:** `0.24316641199165895` (95th percentile of validation reconstruction error). Never altered at runtime.
- **Dominant Signal:** `argmax(mse_per_feature)` across `["temperature_deviation", "current", "voltage"]`.

---

## 4. Layer 3 Combined Alert Engine & Calibration

Layer 3 parameters are calibrated strictly using validation-month windows (`months [1, 3, 7, 9, 11]` in `final_split_manifest.json`) rather than test outcomes (`months [2, 4, 8, 10, 12]`):

- **`tau_on = 0.24316641199165895`:** Matches validation 95th percentile boundary for entering Layer 3 AI hysteresis state.
- **`tau_off = 0.19453312959332716` (`0.80 × tau_on`):** Layer 3 hysteresis band preventing rapid AI alert flapping near the threshold boundary.
- **`n_enter = 2`:** Two consecutive active steps (30 minutes) required to confirm a Layer 3 alert.
- **`min_hold_steps = 3`:** Minimum 45-minute hold once an alert is confirmed.
- **`n_exit = 2`:** Two consecutive clear steps after `min_hold_steps` required to close an alert.
- **`merge_gap_steps = 2`:** Re-activations within 2 steps (30 minutes) of closure in a contiguous stream merge into the prior alert.
- **Source Classification:**
  - `RULE_BASED`: Only Layer 1 rules were active during the alert window.
  - `AI_BASED`: Only Layer 2 AI hysteresis was active during the alert window.
  - `COMBINED`: Both Layer 1 rules and Layer 2 AI hysteresis overlapped during the alert window (or across merged segments); if `escalate_combined_severity` is enabled, severity escalates (`WARNING -> HIGH`, `HIGH -> CRITICAL`).

### Calibration (`layer3_combined_cal.csv`) vs Test (`layer3_combined_test.csv`) Outcomes
- **Validation Calibration Split (5 months, 1,032 windows):** 16 Layer 3 alerts (`15 RULE_BASED`, `0 AI_BASED`, `1 COMBINED` in Month 9).
- **Holdout Test Split (5 months, 1,166 windows):** 24 Layer 3 alerts (`23 RULE_BASED`, `1 AI_BASED` in Month 4, `0 COMBINED`).
