# API Documentation

Base URL: `http://127.0.0.1:8000` (REST prefix `/api/v1`, WebSocket `/ws/replay`)

---

## 1. Health & Overview

- **`GET /api/v1/health`** — Returns backend status, `model_loaded`, `model_runtime_backend`, immutable `frozen_model` specification (`threshold = 0.24316641199165895`, `window_size = 96`, `features`), and current `replay_status`.
- **`GET /api/v1/overview`** — Returns persisted DB metrics (`total_scenarios`, `total_sessions`, `total_rule_events`, `total_ai_anomalies`, `total_combined_alerts`, `alert_distribution`), recent sessions, active replay state, and scenario catalog.
- **`GET /api/v1/monitoring/live`** — Returns active replay snapshot including `observations_history`, `layer2_scores`, `latest_observation`, `latest_layer1`, `latest_layer2`, `latest_layer3`.

---

## 2. Scenarios & Custom Simulation

- **`GET /api/v1/scenarios`** — Lists all validated prepared scenarios (20) and generated custom scenarios.
- **`GET /api/v1/scenarios/{case_id}`** — Returns scenario metadata, validation report, and observation preview rows.
- **`POST /api/v1/scenarios/generate`** — Generates a validated `SIMULATED` 15-minute CSV series (`>= 96` observations):
  - Request JSON: `starting_ambient`, `starting_current`, `starting_voltage`, `profile`, `duration_hours` (`24..168`), optional `name`, `ambient_delta`, `current_delta`, `voltage_delta`, `seed`.

---

## 3. Replay Engine & WebSocket

- **`GET /api/v1/replay/status?include_history=true`** — Returns current replay state.
- **`POST /api/v1/replay/start`** — Body: `{ "case_id": "CASE_01", "speed": "5x" }`. Safely stops any previous replay and starts a new isolated session.
- **`POST /api/v1/replay/pause`** — Pauses active replay.
- **`POST /api/v1/replay/resume`** — Resumes paused replay.
- **`POST /api/v1/replay/stop`** — Stops active replay and persists session results.
- **`POST /api/v1/replay/reset?case_id=...`** — Resets replay state to idle.
- **`POST /api/v1/replay/speed`** — Body: `{ "speed": "1x" | "2x" | "5x" | "10x" | "Fast" }`. Alters playback delay only.
- **`WS /ws/replay`** — Streams `replay_snapshot`, `replay_started`, `replay_tick`, `replay_status`, `replay_completed`, `replay_reset`, and `replay_error` JSON messages.

---

## 4. Detection Layers & Sessions

- **`GET /api/v1/layer1/rules?session_id=...`** — Returns configured rule thresholds, active rules, and rule event history.
- **`GET /api/v1/layer2/anomaly?session_id=...`** — Returns frozen model metadata, sequence readiness (`x/96`), actual reconstruction error, dominant signal, and score history.
- **`GET /api/v1/layer3/alerts?source=...&severity=...&session_id=...`** — Returns combined alerts filterable by `RULE_BASED`, `AI_BASED`, or `COMBINED`.
- **`GET /api/v1/sessions`** — Lists persisted replay sessions.
- **`GET /api/v1/sessions/{session_id}`** — Returns full session observations, Layer 1 events, Layer 2 scores, and Layer 3 alerts.

---

## 5. Reports & Configuration

- **`GET /api/v1/reports/evaluation`** — Returns frozen model metrics, scenario-wise Layer 1/2/3 summaries, historical calibration vs test split summaries, and persisted sessions.
- **`POST /api/v1/reports/regenerate`** — Re-runs batch L1/L2/L3 evaluation across all 20 prepared scenarios and historical splits.
- **`GET /api/v1/reports/download/{report_name}`** — Downloads `layer1_rule_events`, `layer2_replay_scores`, `layer3_combined_cal`, `layer3_combined_test`, or `layer3_summary` as CSV.
- **`GET /api/v1/reports/session/{session_id}/download`** — Downloads a unified CSV report for a specific replay session.
- **`GET /api/v1/config`** — Returns mutable Layer 1, Layer 3, and replay settings plus the read-only `frozen_model` block.
- **`PUT /api/v1/config`** — Updates mutable Layer 1, Layer 3, and replay settings with hysteresis validation (`422` on invalid hysteresis). Frozen model artifacts and AI threshold cannot be modified.
