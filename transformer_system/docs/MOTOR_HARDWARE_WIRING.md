# Motor Hardware Wiring & Electrical Safety Guide

## 1. Critical Electrical Safety Constraint

> [!CAUTION]
> **DO NOT CONNECT THE INA219 TO 230 V AC MAINS.**
>
> The **INA219** is a low-side/high-side **DC** current & voltage monitor rated strictly for **0–26 V DC** bus voltage (`max 3.2 A` on standard `0.1 Ω` shunt modules). Connecting an INA219 to 230 V AC mains will destroy the sensor and ESP32, and presents severe shock and fire hazards.

### Supported Electrical Topologies

| Profile ID | Motor Supply | Current & Voltage Sensing | Safe for INA219? |
|---|---|---|---|
| `dc_bench_12v` | 12 V DC bench motor | Direct high-side INA219 on DC motor supply | **Yes** |
| `dc_bench_24v` | 24 V DC bench motor | Direct high-side INA219 (`<= 26 V DC` max) | **Yes** |
| `ac_isolated_230v` | 230 V AC motor | **Galvanically isolated** AC current transformer (e.g., `SCT-013`) + isolated AC voltage transformer (`ZMPT101B`) into conditioned ADC/isolated front-end | **NO — Do NOT use INA219** |

---

## 2. ESP32 DevKit V1 Pinout (Default Configurable Firmware Mapping)

All pins are configurable in `transformer_system/iot/esp32_motor_monitor/include/config.h` (copied from `config.example.h`).

| Sensor | Signal | ESP32 GPIO | Protocol | Pull-Up / Conditioning Required |
|---|---|---|---|---|
| **DHT22** | `DATA` | `GPIO 15` | Single-wire digital | `10 kΩ` pull-up from `DATA` to `3.3 V` (built-in on 3-pin breakout modules) |
| **DHT22** | `VCC / GND` | `3.3 V / GND` | Power | Common ground with ESP32 |
| **DS18B20** | `DQ` | `GPIO 4` | Dallas OneWire | **Mandatory `4.7 kΩ` pull-up** from `DQ` to `3.3 V` |
| **DS18B20** | `VCC / GND` | `3.3 V / GND` | Power | Waterproof probe recommended on motor casing |
| **INA219** | `SDA` | `GPIO 21` | I2C (`0x40`) | `3.3 V` logic; I2C pull-ups usually on breakout |
| **INA219** | `SCL` | `GPIO 22` | I2C (`0x40`) | `3.3 V` logic |
| **INA219** | `VIN+ / VIN-` | DC Motor Supply | High-side shunt | Low-voltage DC (`0–26 V DC`) ONLY; share DC ground with ESP32 |
| **SW-420** | `DO` | `GPIO 14` | Digital Interrupt | Configured `RISING` edge ISR with `25 ms` debounce |
| **SW-420** | `VCC / GND` | `3.3 V / GND` | Power | Adjust onboard potentiometer just below steady vibration false-trigger |

---

## 3. Sensor Fault Signatures Handled by Firmware & Backend
- **DS18B20 disconnected / missing pull-up:** Reads `-127.0 °C` or power-on reset `85.0 °C` -> firmware transmits marker -> backend marks `ds18b20` as `OUT_OF_RANGE` and withholds invalid temperature from features/rules.
- **DHT22 read failure (`NaN`):** Firmware transmits `null` -> backend marks `dht22_temperature` / `dht22_humidity` as `NAN`.
- **INA219 negative current:** Verify `VIN+` (supply side) and `VIN-` (motor load side) polarity.
