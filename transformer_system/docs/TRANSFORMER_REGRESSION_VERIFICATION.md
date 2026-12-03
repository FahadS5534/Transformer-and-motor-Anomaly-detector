# Transformer Regression Verification Report

**Verification Date:** 2026-12-03  
**Database Verified:** `transformer_system/backend/transformer_monitoring.db`

---

## 1. Frozen Model Specifications Preserved

| Specification | Required Frozen Value | Verified Status |
|---|---|---|
| Feature order | `("temperature_deviation", "current", "voltage")` | Preserved (`app/config.py`) |
| Input shape | `(96, 3)` | Preserved (`FROZEN_WINDOW_SIZE = 96`) |
| Sampling interval | `15 minutes` (24-hour window) | Preserved (`FROZEN_INTERVAL_MINUTES = 15`) |
| Anomaly threshold | `0.24316641199165895` | Preserved (`FROZEN_ANOMALY_THRESHOLD`) |
| Model artifact | `models/final_lstm_autoencoder.keras` | Unmodified |
| Scaler artifact | `models/final_scaler.joblib` | Unmodified |
| Seasonal baseline | `models/final_seasonal_temperature_baseline.json` | Unmodified |

---

## 2. Before-and-After Automated Test Comparison

### Before Motor Integration (`pytest -v transformer_system\tests`)
- **Result:** `15 passed` in `12.02s`

### After Motor & ESP32 IoT Integration (`pytest -v transformer_system\tests`)
- **Result:** `29 passed` in `28.11s` (all `15` original transformer tests + `14` new motor, simulation, replay, IoT, and unified coexistence tests)

| Transformer Test | Before | After |
|---|---|---|
| `tests/test_layer1_rules.py::test_all_six_rules_can_trigger` | PASSED | PASSED |
| `tests/test_layer1_rules.py::test_hysteresis_persistence_and_recovery` | PASSED | PASSED |
| `tests/test_layer1_rules.py::test_timestamp_gap_closes_open_event_and_resets_counters` | PASSED | PASSED |
| `tests/test_layer2_anomaly.py::test_layer2_no_inference_before_96_and_normal_vs_anomaly` | PASSED | PASSED |
| `tests/test_layer3_engine.py::test_rule_only_ai_only_and_combined_sources` | PASSED | PASSED |
| `tests/test_layer3_engine.py::test_event_merging_and_gap_reset` | PASSED | PASSED |
| `tests/test_model_integration.py::test_frozen_model_and_scaler_load` | PASSED | PASSED |
| `tests/test_model_integration.py::test_seasonal_baseline_lookup_and_fallback` | PASSED | PASSED |
| `tests/test_model_integration.py::test_insufficient_history_and_no_timestamp_feature` | PASSED | PASSED |
| `tests/test_model_integration.py::test_timestamp_gap_resets_sequence_buffer` | PASSED | PASSED |
| `tests/test_model_integration.py::test_reproduce_saved_test_results_sample` | PASSED | PASSED |
| `tests/test_replay_and_api.py::test_api_endpoints_and_config_guards` | PASSED | PASSED |
| `tests/test_replay_and_api.py::test_replay_controls_websocket_switching_and_persistence` | PASSED | PASSED |
| `tests/test_scenarios.py::test_all_20_prepared_scenarios_valid` | PASSED | PASSED |
| `tests/test_scenarios.py::test_custom_simulation_generator_and_cleanup` | PASSED | PASSED |

---

## 3. Frozen Model Reproduction (`verify_model.py`) After Integration
- **Command:** `transformer_system\backend\.venv\Scripts\python.exe transformer_system\backend\verify_model.py`
- **Saved test rows matched:** `1,166 / 1,166` (`100.00%` anomaly & dominant signal agreement)
- **Max `|rec_err diff|`:** `0.0000001823`
- **Validation 95th percentile:** `0.2431663841` (frozen `0.2431664120`)
- **Result:** **ALL FROZEN MODEL VERIFICATION CHECKS PASSED.**

---

## 4. Static Isolation & Database Preservation
- `test_motor_isolation_from_transformer_modules` verified via Python AST scan that no file under `app/motor/` imports `app.layer*`, `app.model_service`, `app.preprocessing`, `app.replay_engine`, or references `SensorReading` / `replay_sessions`.
- Existing transformer SQLite tables (`scenarios_meta`, `replay_sessions`, `observations`, `layer1_events`, `layer2_scores`, `layer3_alerts`) and reports (`reports/*.csv`) remain completely untouched.
