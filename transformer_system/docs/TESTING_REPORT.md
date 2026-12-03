# Testing Report

**Test Execution Date:** 2026-12-03  
**Python Environment:** `transformer_system/backend/.venv/Scripts/python.exe` (Python 3.14.0rc3, `win_arm64`)  
**Frontend Toolchain:** Node.js `v26.8.1`, npm `11.19.0`, TypeScript `5.8.0`, Vite `6.4.6`

---

## 1. Frozen Model Verification (`verify_model.py`)

Command: `transformer_system\backend\.venv\Scripts\python.exe transformer_system\backend\verify_model.py`  
Result: **PASSED**

- Matched `1,166 / 1,166` windows in `models/final_test_results.csv`
- Max `|reconstruction_error diff|`: `0.0000001823`
- Mean `|reconstruction_error diff|`: `0.0000000261`
- `is_anomaly` agreement: `100.00% (1,166 / 1,166)`
- `dominant_signal` agreement: `100.00% (1,166 / 1,166)`
- Validation split (`1,032` windows): mean MSE `0.0825042320` (saved `0.0825042390`), 95th percentile `0.2431663841` (frozen `0.2431664120`).

---

## 2. Automated Backend & Pipeline Test Suite (`pytest`)

Command: `transformer_system\backend\.venv\Scripts\pytest.exe -v transformer_system\tests`

| Test File | Test Function | Outcome |
|---|---|---|
| `test_layer1_rules.py` | `test_all_six_rules_can_trigger` | PASSED |
| `test_layer1_rules.py` | `test_hysteresis_persistence_and_recovery` | PASSED |
| `test_layer1_rules.py` | `test_timestamp_gap_closes_open_event_and_resets_counters` | PASSED |
| `test_layer2_anomaly.py` | `test_layer2_no_inference_before_96_and_normal_vs_anomaly` | PASSED |
| `test_layer3_engine.py` | `test_rule_only_ai_only_and_combined_sources` | PASSED |
| `test_layer3_engine.py` | `test_event_merging_and_gap_reset` | PASSED |
| `test_model_integration.py` | `test_frozen_model_and_scaler_load` | PASSED |
| `test_model_integration.py` | `test_seasonal_baseline_lookup_and_fallback` | PASSED |
| `test_model_integration.py` | `test_insufficient_history_and_no_timestamp_feature` | PASSED |
| `test_model_integration.py` | `test_timestamp_gap_resets_sequence_buffer` | PASSED |
| `test_model_integration.py` | `test_reproduce_saved_test_results_sample` | PASSED |
| `test_replay_and_api.py` | `test_api_endpoints_and_config_guards` | PASSED |
| `test_replay_and_api.py` | `test_replay_controls_websocket_switching_and_persistence` | PASSED |
| `test_scenarios.py` | `test_all_20_prepared_scenarios_valid` | PASSED |
| `test_scenarios.py` | `test_custom_simulation_generator_and_cleanup` | PASSED |

**Summary:** `15 passed` (executed against real frozen artifacts, FastAPI `TestClient`, WebSocket `/ws/replay`, and SQLite persistence).

---

## 3. Frontend Typecheck & Production Build

Command: `cd transformer_system\frontend && npm run build` (`tsc -b && vite build`)  
Result: **PASSED** (`2070 modules transformed`, `dist/index.html` + bundle emitted in `12.89s`).
