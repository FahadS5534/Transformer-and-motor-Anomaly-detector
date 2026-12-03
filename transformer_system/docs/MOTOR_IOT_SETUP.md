# Motor IoT & ESP32 Setup Guide

## 1. End-to-End IoT Data Path

```text
Physical Sensors (DHT22, DS18B20, INA219 [DC <=26V], SW-420)
   -> ESP32 DevKit V1 (Wi-Fi 2.4 GHz + NTP UTC + Offline FIFO Queue)
   -> HTTP POST /api/v1/motor/ingest (X-Device-Key auth)
   -> Backend Validation -> State Machine -> Features & Physics -> R1–R7 -> Health & Alerts
   -> SQLite (motor_* tables) + WebSocket (/ws/motor)
   -> Unified GridGuard AI Dashboard
```

## 2. Backend Preparation

1. Start the unified FastAPI server from `transformer_system/backend/`:
   ```powershell
   .\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
   ```
   *(Bind `--host 0.0.0.0` so the ESP32 on your local 2.4 GHz Wi-Fi LAN can reach port `8000`.)*

2. Optionally register your ESP32 device and API key in the UI under **System -> Device Management** (`/system/devices`) or via `POST /api/v1/motor/devices/register`:
   ```json
   {
     "device_id": "esp32-motor-A",
     "motor_id": "motor-A",
     "name": "ESP32 Bench Motor Node",
     "hardware_profile": "dc_bench_12v",
     "api_key": "your-strong-device-key",
     "heartbeat_timeout_s": 15
   }
   ```
   You can also enforce global keys via the `MOTOR_DEVICE_API_KEYS` environment variable.

## 3. ESP32 Firmware Configuration & Flashing

1. Navigate to `transformer_system/iot/esp32_motor_monitor/`.
2. Copy `include/config.example.h` to `include/config.h` (git-ignored).
3. Edit `include/config.h`:
   - `WIFI_SSID` / `WIFI_PASSWORD` (must be **2.4 GHz** Wi-Fi).
   - `API_INGEST_URL`: e.g. `"http://<YOUR_PC_LAN_IP>:8000/api/v1/motor/ingest"`.
   - `DEVICE_API_KEY`: matching registered key (or `""` for local dev open mode).
   - `HARDWARE_PROFILE`: `"dc_bench_12v"` or `"dc_bench_24v"` for INA219 bench motors.
4. Flash with PlatformIO:
   ```bash
   pio run --target upload
   pio device monitor -b 115200
   ```

## 4. Verification Without Physical Hardware

Use the included Python ESP32 simulator (`transformer_system/iot/esp32_motor_monitor/esp32_simulator.py`):

```powershell
cd transformer_system\iot\esp32_motor_monitor
..\..\backend\.venv\Scripts\python.exe esp32_simulator.py --count 20 --interval 1.5
```

Fault injection modes: `--fault ds18b20_unplugged`, `--fault overtemp`, `--fault nan_dht22`.

## 5. Offline Buffering & Heartbeat Monitoring

- **Offline Ring Buffer:** Firmware retains up to `30` readings in RAM during temporary Wi-Fi or server outages and flushes chronologically on reconnect.
- **Heartbeat Timeout:** Backend marks a device `ONLINE` only if `now - last_seen_ts <= heartbeat_timeout_s` (default `15 s`). Historical readings alone never display a device as `LIVE`.
