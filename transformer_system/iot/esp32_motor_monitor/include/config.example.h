#pragma once

// Copy this file to include/config.h and fill in your local environment values.
// NEVER commit private Wi-Fi credentials or API keys to version control.

// Wi-Fi Configuration (2.4 GHz required for ESP32)
#define WIFI_SSID               "YOUR_WIFI_SSID"
#define WIFI_PASSWORD           "YOUR_WIFI_PASSWORD"

// Backend Ingestion Endpoint
#define API_INGEST_URL          "http://192.168.1.100:8000/api/v1/motor/ingest"
#define DEVICE_API_KEY          ""  // Optional X-Device-Key header (leave "" if open dev mode)

// Identity & Profile
#define DEVICE_ID               "esp32-motor-A"
#define MOTOR_ID                "motor-A"
#define FIRMWARE_VERSION        "1.0.0"
// WARNING: INA219 is low-voltage DC (0-26 V DC) ONLY.
// NEVER wire INA219 to 230 V AC mains.
#define HARDWARE_PROFILE        "dc_bench_12v"

// Configurable GPIO Pin Mapping (ESP32 DevKit V1)
#define PIN_DHT22               15   // Requires 10k pull-up to 3.3V if bare sensor
#define PIN_DS18B20             4    // Requires 4.7k pull-up resistor between DQ and 3.3V
#define PIN_SW420               14   // Digital output (DO) with hardware interrupt
#define PIN_I2C_SDA             21   // INA219 SDA
#define PIN_I2C_SCL             22   // INA219 SCL

// Acquisition & Buffering Parameters
#define REPORT_INTERVAL_MS      2000 // 2-second reporting cadence (matches DHT22/DS18B20 min period)
#define SW420_DEBOUNCE_US       25000 // 25 ms interrupt debounce
#define HTTP_TIMEOUT_MS         4000
#define OFFLINE_QUEUE_CAPACITY  30   // Bounded FIFO buffer when Wi-Fi/backend unreachable
#define NTP_SERVER_PRIMARY      "pool.ntp.org"
#define NTP_SERVER_SECONDARY    "time.nist.gov"
