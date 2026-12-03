# Motor Monitoring & IoT API Documentation

Base URL: `http://127.0.0.1:8000`  
All Motor REST endpoints live under `/api/v1/motor/*` (plus `/api/v1/unified/overview`), preserving all existing Transformer `/api/v1/*` routes untouched.

---

## 1. Ingestion & Overview

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/motor/ingest` | Ingest a `LIVE`, `SIMULATION`, `DUMMY`, `RECORDED`, or `REPLAY` observation. Optional `X-Device-Key` auth for `LIVE` devices. Rejects duplicate/out-of-order timestamps with `422`. Broadcasts committed result to `/ws/motor`. |
| `GET` | `/api/v1/motor/overview` | Aggregated motor status, latest reading/feature/health, active alerts, R1–R7 status, device connectivity, and active simulations/replays. |
| `GET` | `/api/v1/unified/overview` | Combined Transformer + Motor overview preserving source isolation. |
| `GET` | `/api/v1/motor/config` | Read-only redacted `motor_config.yaml` thresholds, weights, profiles, and IoT settings. |
| `GET` | `/api/v1/motor/baselines` | Rolling baseline stats for `(motor_id, source)`. |

### Sample `POST /api/v1/motor/ingest` Payload
```json
{
  "timestamp": "2026-12-03T12:00:00.000Z",
  "run_id": "esp32_run_01",
  "source": "LIVE",
  "motor_id": "motor-A",
  "device_id": "esp32-motor-A",
  "t_amb": 29.8,
  "humidity": 53.5,
  "t_motor": 38.4,
  "current_mA": 1120.0,
  "voltage_V": 12.04,
  "power_W": 13.485,
  "vibration_count": 3,
  "wifi_rssi": -58,
  "uptime_s": 140,
  "firmware_version": "1.0.0",
  "hardware_profile": "dc_bench_12v"
}
```

---

## 2. Readings, Health, Rules, State & Alerts

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/motor/readings/latest` | Latest reading + engineered feature bundle (`motor_id`, `source`). |
| `GET` | `/api/v1/motor/readings` | Historical readings + features (`from_time`, `to_time`, `limit`). |
| `GET` | `/api/v1/motor/health` | Latest health score, band, breakdown, explanation + up to 200 historical samples. |
| `GET` | `/api/v1/motor/dq` | Independent Data Quality score (`valid_sensors / 5 * 100`). |
| `GET` | `/api/v1/motor/rules/status` | Latest evaluation status for each rule `R1`–`R7`. |
| `GET` | `/api/v1/motor/events` | Historical rule evaluation log (filter by `rule_id`, `severity`). |
| `GET` | `/api/v1/motor/state` | `MotorRuntimeState`, state transitions, and protective trip history. |
| `POST` | `/api/v1/motor/state/reset` | Reset latched software protective trip (enforces `reset_requires_below_for_s=30s` and `>=3` valid sensors unless `force=true` on non-`LIVE` source). |
| `POST` | `/api/v1/motor/state/trips/{trip_id}/ack` | Acknowledge protective trip event. |
| `GET` | `/api/v1/motor/alerts` | Filterable motor alerts (`motor_id`, `source`, `status`, `severity`, `acknowledged`). |
| `GET` | `/api/v1/motor/alerts/{alert_id}` | Alert detail + full `motor_alert_hit_history`. |
| `POST` | `/api/v1/motor/alerts/{alert_id}/ack` | Acknowledge alert (`409` if already acknowledged). |

---

## 3. Simulation, Dummy Scenarios, Replay & CSV

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/motor/simulation/scenarios` | List the 6 documented simulation scenarios (`NORMAL`, `HIGH_TEMPERATURE`, `VERY_HIGH_TEMPERATURE`, `HIGH_LOAD`, `ABNORMAL_HEATING`, `COOLING_PROBLEM`) and default parameters. |
| `POST` | `/api/v1/motor/simulation/start` | Start background simulation feed into `SIMULATION` source. |
| `POST` | `/api/v1/motor/simulation/pause` | Pause running simulation. |
| `POST` | `/api/v1/motor/simulation/resume` | Resume paused simulation. |
| `POST` | `/api/v1/motor/simulation/speed` | Dynamically adjust playback speed (`0.1`–`20.0`). |
| `POST` | `/api/v1/motor/simulation/stop` | Stop running simulation. |
| `POST` | `/api/v1/motor/simulation/reset` | Stop active simulations and clear `SIMULATION` runtime state. |
| `GET` | `/api/v1/motor/simulation/active` | List active simulation runs. |
| `POST` | `/api/v1/motor/scenario/{start,pause,resume,stop,reset}` | Control 9 `DUMMY` fault-injection presets (`normal`, `high_ambient`, `high_load`, `restricted_airflow`, `slow_cooling`, `repeated_cycling`, `sensor_unplugged`, `spike`, `flatline`). |
| `POST` | `/api/v1/motor/runs/{run_id}/replay` | Replay recorded/simulated run into `REPLAY` source (`sync=false` streams asynchronously over WS; `sync=true` waits and returns `matches_original_pct`). |
| `POST` | `/api/v1/motor/replay/{pause,resume,stop,speed,reset}` | Replay playback controls + `GET /api/v1/motor/replay/status`. |
| `POST` | `/api/v1/motor/runs/import` | Import UTF-8 CSV into `RECORDED` run with per-line error reporting. |
| `GET` | `/api/v1/motor/runs/{run_id}/export.csv` | Export run readings in chronological UTC CSV format. |

---

## 4. ESP32 IoT Device Management & WebSockets

| Method / Protocol | Path | Description |
|---|---|---|
| `GET` | `/api/v1/motor/devices` | List registered/active ESP32 devices with `ONLINE`/`DEGRADED`/`OFFLINE` heartbeat status. |
| `POST` | `/api/v1/motor/devices/register` | Register/update device `motor_id`, `hardware_profile`, `heartbeat_timeout_s`, and optional `api_key`. |
| `GET` | `/api/v1/motor/devices/{device_id}` | Single device connectivity and sensor health details. |
| `WS` | `/ws/motor?motor_id=motor-A&source=LIVE` | Real-time committed readings, features, rules, health, and DQ stream isolated by `(motor_id, source)`. |
| `WS` | `/ws/motor/{motor_id}/state` | Real-time motor state-machine transition stream. |
