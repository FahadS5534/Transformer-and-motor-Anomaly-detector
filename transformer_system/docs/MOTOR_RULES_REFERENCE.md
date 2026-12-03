# Motor Rules R1–R7, State Machine, Protection & Health Reference

All parameters are loaded from `transformer_system/backend/app/motor/motor_config.yaml` (single source of truth).

---

## 1. Motor Rules (R1–R7)

| Rule | Name | Inputs | Warning Threshold | Critical Threshold | Notes |
|---|---|---|---|---|---|
| **R1** | High Ambient Temperature | `dht22_temperature`, `t_amb` baseline | `>= 40.0 °C` OR `+8.0 °C` over baseline | `>= 45.0 °C` OR `+12.0 °C` over baseline | `LIVE`/`RECORDED` collect real rolling baseline (`min_samples=30`, `window=500`). |
| **R2** | High Load + High Ambient | `dht22_temperature`, `ina219` | `T_amb >= 38.0 °C` AND `I/I_rated >= 0.90` | `T_amb >= 42.0 °C` AND `I/I_rated >= 1.00` | Skipped during `STARTING`. Suppresses R1 health deduction when active. |
| **R3** | Abnormal Temp Rise Rate | `ds18b20` OLS slope (`300s`, `>=30` samples) | `>= 2.0 °C/min` | `>= 5.0 °C/min` | `SKIPPED (COLD_START)` until 30 samples; skipped during `STARTING`. |
| **R4** | Excess Temp Under Normal Load | `residual_K = T_motor - T_expected` | `|residual| >= 5.0 K` | `|residual| >= 8.0 K` | Evaluated only inside nominal load (`±10%`) & ambient (`±10%`) band. |
| **R5** | Slow Cooling | `tau_s` fit in `COOLING` (`R^2 >= 0.80`) | `tau_s / baseline_tau >= 1.5x` | `tau_s / baseline_tau >= 2.0x` | `SKIPPED_STATE` when not `COOLING`. |
| **R6** | Repeated Abnormal Thermal Cycles | `cycle_count_abnormal` (`T >= 75 °C` or fast rise, `60s` min gap) | `>= 100` cycles | `>= 200` cycles | Hysteresis clears below `55 °C`. |
| **R7** | Cumulative Thermal Stress | `degree_minutes_window` (`60m` above `55 °C`) | `>= 1000.0 deg-min` | `>= 2000.0 deg-min` | Gap-safe integration (`dt <= 120s`). |

### Rule Persistence & Hysteresis
- `persistence_warn_n = 2`, `persistence_crit_n = 3`, `clear_n = 5`.
- `SKIPPED` and `UNAVAILABLE` evaluations preserve debounce counters untouched.

---

## 2. State Machine (`OFF`, `STARTING`, `RUNNING`, `COOLING`, `SENSOR_ERROR`)

- `OFF -> STARTING`: `I > 0.05 * I_rated` (`100 mA`).
- `STARTING -> RUNNING`: `I > 0.20 * I_rated` (`400 mA`) after `starting_min_s` (`10 s`).
- `STARTING -> SENSOR_ERROR`: `STARTING` exceeds `starting_watchdog_s` (`20 s`) without reaching running current (emits `STARTUP_WATCHDOG` alert once per episode).
- `RUNNING -> COOLING`: `I < 0.10 * I_rated` (`200 mA`) for `stop_s` (`10 s`).
- `COOLING -> RUNNING`: `I > 0.20 * I_rated` (restart).
- `COOLING -> OFF`: `I < 0.02 * I_rated` (`40 mA`) for `off_s` (`60 s`).
- `Any -> SENSOR_ERROR`: `>= 2` invalid sensors (`bad_sensors >= 2`).
- `SENSOR_ERROR -> RUNNING / OFF`: `>= 3` valid sensors sustained for `sensor_error_clear_good_s` (`10 s`).

---

## 3. Software Protective Trip Latch

- **Casing Trip:** `T_motor >= 85.0 °C` for `3` consecutive valid samples (`valid_sensors >= 3`).
- **Current Trip:** `I >= 1.50 * I_rated` (`3000 mA`) for `2` consecutive valid samples (`valid_sensors >= 3`).
- **Latching & Safe Reset:** Remains latched even if subsequent readings normalize; overrides Health Score to `0.0 (Critical, PROTECTIVE_TRIP)`. Reset requires conditions below thresholds with `>= 3` valid sensors for `30 s` (`reset_requires_below_for_s`).
- *Disclaimer: Software alerts and protective trip latches are diagnostic software indicators, not certified hardware electrical protection.*

---

## 4. Health Score & Data Quality

- **Weights:** `R1: 5`, `R2: 18`, `R3: 17`, `R4: 20`, `R5: 12`, `R6: 10`, `R7: 18` (sum `= 100`).
- **Severity Factors:** `Normal = 0.0`, `Warning = 0.35`, `Critical = 1.0`.
- **Bands:** `Healthy [85, 100]`, `Good [70, 85)`, `Degraded [50, 70)`, `Poor [25, 50)`, `Critical [0, 25)`.
- **Data Quality:** `valid_sensors / 5 * 100%` — tracked completely independently from Health Score.
