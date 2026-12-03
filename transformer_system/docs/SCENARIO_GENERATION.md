# Scenario Generation & Validation Documentation

## 1. Historical Dataset Inspection Summary

Source dataset (read-only): `d:\power-sentinal-ai\models\transformer_3feature_cleaned.csv`
- **Rows:** 18,283 (`2019-06-27 09:45:00` to `2020-04-14 00:30:00`)
- **Interval:** 15 minutes (18,247 consecutive 15-min steps, 35 gaps > 15 min)
- **Columns:** `timestamp` (raw header `' cleaDeviceTimeStamp'`), `temperature` (ambient site temperature), `current`, `voltage`
- **Base Historical Segment Selected for Prepared Scenarios:**
  - `2019-10-24 15:45:00` to `2019-10-26 15:30:00` (192 contiguous 15-min observations = 48 hours = 97 valid 96-step AI windows)
  - Natural observed ranges in base segment: `ambient` 22.0–33.0 °C (October baseline = 27.0 °C), `current` 28.5–132.5 A, `voltage` 236.9–250.5 V.

---

## 2. Prepared Scenarios (20 Cases)

Location: `transformer_system/simulation_data/prepared_scenarios/`  
Manifest: `transformer_system/simulation_data/prepared_scenarios/manifest.json`

All 20 CSV files use schema `timestamp, ambient, current, voltage` at strict 15-minute intervals (192 rows each, 97 valid 96-step windows). Smooth cosine ramp-up / plateau / ramp-down envelopes (`_smooth_window`) are applied over the middle portion of the 48-hour sequence so initial warm-up history (`0..48+`), event onset, peak behavior, and recovery are observable without sudden artificial jumps or duplicated rows.

| Case ID | Filename | Scenario Name | Group | Data Source | Parameters Modified |
|---|---|---|---|---|---|
| `CASE_01` | `case_01_normal.csv` | Normal transformer operation | A: Normal & Temp | `historical` | None (unmodified) |
| `CASE_02` | `case_02_slight_temperature_rise.csv` | Slight gradual temperature rise | A: Normal & Temp | `modified_historical` | `ambient` (+5.5 °C ramp) |
| `CASE_03` | `case_03_sustained_high_temperature.csv` | Sustained high temperature | A: Normal & Temp | `modified_historical` | `ambient` (+11.5 °C plateau) |
| `CASE_04` | `case_04_rapid_temperature_rise.csv` | Rapid temperature rise | A: Normal & Temp | `modified_historical` | `ambient` (+16.0 °C rapid ramp) |
| `CASE_05` | `case_05_sustained_overheating.csv` | Sustained overheating | A: Normal & Temp | `modified_historical` | `ambient` (+17.5 °C prolonged) |
| `CASE_06` | `case_06_slight_current_increase.csv` | Slight current increase | B: Current & Volt | `modified_historical` | `current` (+30.0 A bump) |
| `CASE_07` | `case_07_sustained_high_current.csv` | Sustained high current | B: Current & Volt | `modified_historical` | `current` (+78.0 A plateau) |
| `CASE_08` | `case_08_repeated_current_spikes.csv` | Repeated current spikes | B: Current & Volt | `modified_historical` | `current` (4× +105 A surges) |
| `CASE_09` | `case_09_low_voltage.csv` | Low voltage | B: Current & Volt | `modified_historical` | `voltage` (-32.0 V sag) |
| `CASE_10` | `case_10_high_voltage.csv` | High voltage | B: Current & Volt | `modified_historical` | `voltage` (+17.5 V swell) |
| `CASE_11` | `case_11_high_temp_high_current.csv` | High temperature + high current | C: Combined | `modified_historical` | `ambient` (+12.5 °C), `current` (+75 A) |
| `CASE_12` | `case_12_high_temp_low_voltage.csv` | High temperature + low voltage | C: Combined | `modified_historical` | `ambient` (+12.5 °C), `voltage` (-32 V) |
| `CASE_13` | `case_13_high_temp_high_voltage.csv` | High temperature + high voltage | C: Combined | `modified_historical` | `ambient` (+12.5 °C), `voltage` (+17.5 V) |
| `CASE_14` | `case_14_high_current_low_voltage.csv` | High current + low voltage | C: Combined | `modified_historical` | `current` (+82 A), `voltage` (-34 V) |
| `CASE_15` | `case_15_high_current_voltage_fluctuations.csv` | High current + voltage fluctuations | C: Combined | `modified_historical` | `current` (+72 A), `voltage` (±26 V) |
| `CASE_16` | `case_16_temp_rise_current_surge.csv` | Temperature rise + current surge | D: Complex | `modified_historical` | `ambient` (+13 °C), `current` (+108 A surge) |
| `CASE_17` | `case_17_temp_rise_current_low_voltage.csv` | Temp rise + current increase + low voltage | D: Complex | `modified_historical` | `ambient` (+11.5 °C), `current` (+70 A), `voltage` (-31 V) |
| `CASE_18` | `case_18_temp_rise_current_high_voltage.csv` | Temp rise + current increase + high voltage | D: Complex | `modified_historical` | `ambient` (+11.5 °C), `current` (+70 A), `voltage` (+17 V) |
| `CASE_19` | `case_19_repeated_thermal_electrical_fluctuations.csv` | Repeated thermal & electrical fluctuations | D: Complex | `modified_historical` | `ambient` (+13.5 °C wave), `current` (+85 A wave), `voltage` (±27 V wave) |
| `CASE_20` | `case_20_severe_combined_condition.csv` | Severe combined abnormal operating condition | D: Complex | `modified_historical` | `ambient` (+18 °C), `current` (+112 A), `voltage` (-38 V) |

---

## 3. Custom Simulation Generator

- Stored separately in `transformer_system/simulation_data/generated_scenarios/`.
- Always tagged `source_type = "generated"`, `data_origin = "synthetic"`, `data_label = "SIMULATED"`.
- Accepts `starting_ambient`, `starting_current`, `starting_voltage`, `profile` (`normal`, `mild_temperature_rise`, `high_temperature`, `current_overload`, `voltage_abnormality`, `combined_abnormality`, `custom_variation`), `duration_hours` (24–168h, guaranteeing `>= 96` observations), and optional deltas/seed.
- Generates smooth 24h diurnal cycles + deterministic Gaussian variation + cosine perturbation envelope, clamped within documented physical bounds:
  - `ambient`: `[-10.0, 75.0]` °C
  - `current`: `[0.0, 400.0]` A
  - `voltage`: `[100.0, 320.0]` V
- Never hardcodes or guarantees an AI detection outcome; all observations pass through the genuine Layer 1 → Layer 2 → Layer 3 pipeline.

---

## 4. Scenario Validation Rules (`scenario_validator.py`)

Every prepared and generated CSV must pass:
1. Required columns: `timestamp, ambient, current, voltage`.
2. Minimum `96` observations.
3. Strictly ascending parseable timestamps with exact `15-minute` spacing (`900 seconds`).
4. Finite numeric values with zero NaNs/infinities.
5. Range bounds compliance (`VALUE_BOUNDS`).
6. Zero duplicate timestamps and no artificial row repetition (`max_run < 12` consecutive identical rows, `< 50%` exact duplicate tuples).
7. Full preprocessing compatibility via `SequencePreprocessor` producing `>= 1` valid `(1, 96, 3)` scaled tensor.
