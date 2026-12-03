# ESP32 Motor Monitor Firmware (`esp32_motor_monitor`)

PlatformIO / Arduino C++ firmware for acquiring motor & ambient sensors on an ESP32 DevKit V1 and streaming validated JSON telemetry to `POST /api/v1/motor/ingest`.

## Hardware Safety Warning

> **CRITICAL:** The **INA219** sensor module is rated for **low-voltage DC (0–26 V DC)** only.
> **NEVER** connect an INA219 to 230 V AC mains.
> For 230 V AC motors, use galvanically isolated AC voltage/current transducers (e.g., `ZMPT101B` + split-core CT `SCT-013` or isolated Hall-effect module) and keep mains wiring completely isolated from the ESP32 and low-voltage sensors.

See [`docs/MOTOR_HARDWARE_WIRING.md`](../../docs/MOTOR_HARDWARE_WIRING.md) and [`docs/MOTOR_IOT_SETUP.md`](../../docs/MOTOR_IOT_SETUP.md) for complete wiring and setup details.

## Configuration

1. Copy `include/config.example.h` to `include/config.h` (ignored by Git).
2. Set `WIFI_SSID`, `WIFI_PASSWORD`, `API_INGEST_URL`, and optional `DEVICE_API_KEY`.
3. Build and flash via PlatformIO:
   ```bash
   cd transformer_system/iot/esp32_motor_monitor
   pio run --target upload
   pio device monitor -b 115200
   ```

## Software-Only Verification (Without Physical Hardware)

```powershell
..\..\backend\.venv\Scripts\python.exe esp32_simulator.py --count 15 --interval 1.0
```
