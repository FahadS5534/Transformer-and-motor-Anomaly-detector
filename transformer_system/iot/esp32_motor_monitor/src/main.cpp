/**
 * GridGuard AI — ESP32 Motor Monitoring Firmware
 *
 * Sensors:
 *   - DHT22   : Ambient temperature & humidity (One-wire digital)
 *   - DS18B20 : Motor casing temperature (Dallas OneWire, 4.7k pull-up required)
 *   - INA219  : Low-voltage DC voltage, current & power (I2C, 0-26 V DC MAX!)
 *   - SW-420  : Mechanical vibration event counter (Digital interrupt + debounce)
 *
 * SAFETY NOTICE:
 *   The INA219 is rated strictly for low-voltage DC (0-26 V DC).
 *   DO NOT connect INA219 to 230 V AC mains. Use galvanically isolated CT/VT
 *   transducers for AC mains installations.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <time.h>

#include <ArduinoJson.h>
#include <DHT.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_INA219.h>

#if __has_include("config.h")
  #include "config.h"
#else
  #include "config.example.h"
#endif

#define DHTTYPE DHT22

static DHT dht(PIN_DHT22, DHTTYPE);
static OneWire oneWire(PIN_DS18B20);
static DallasTemperature ds18b20(&oneWire);
static Adafruit_INA219 ina219;

static bool ina219Ready = false;
static String currentRunId;

// SW-420 vibration interrupt state
static portMUX_TYPE vibMux = portMUX_INITIALIZER_UNLOCKED;
static volatile uint32_t vibPulseCount = 0;
static volatile uint32_t lastVibMicros = 0;

// Bounded offline FIFO ring buffer for HTTP retry
static String offlineQueue[OFFLINE_QUEUE_CAPACITY];
static size_t queueHead = 0;
static size_t queueTail = 0;
static size_t queueCount = 0;
static uint32_t droppedReadings = 0;

// Wi-Fi backoff state
static uint32_t lastWifiAttemptMs = 0;
static uint32_t wifiBackoffMs = 2000;
static uint32_t lastSampleMs = 0;
static uint32_t lastFallbackEpochSec = 1764750000UL;

void IRAM_ATTR onVibrationEdge() {
  uint32_t nowUs = micros();
  if ((uint32_t)(nowUs - lastVibMicros) >= SW420_DEBOUNCE_US) {
    portENTER_CRITICAL_ISR(&vibMux);
    vibPulseCount++;
    lastVibMicros = nowUs;
    portEXIT_CRITICAL_ISR(&vibMux);
  }
}

static void enqueuePayload(const String& jsonPayload) {
  if (queueCount == OFFLINE_QUEUE_CAPACITY) {
    // Drop oldest entry when bounded ring buffer is full
    queueHead = (queueHead + 1) % OFFLINE_QUEUE_CAPACITY;
    queueCount--;
    droppedReadings++;
    Serial.printf("[WARN] Offline queue full; dropped oldest reading (total dropped=%lu)\n",
                  (unsigned long)droppedReadings);
  }
  offlineQueue[queueTail] = jsonPayload;
  queueTail = (queueTail + 1) % OFFLINE_QUEUE_CAPACITY;
  queueCount++;
}

static bool peekQueue(String& out) {
  if (queueCount == 0) return false;
  out = offlineQueue[queueHead];
  return true;
}

static void popQueue() {
  if (queueCount == 0) return;
  offlineQueue[queueHead] = "";
  queueHead = (queueHead + 1) % OFFLINE_QUEUE_CAPACITY;
  queueCount--;
}

static String buildRunId() {
  uint64_t mac = ESP.getEfuseMac();
  char buf[48];
  snprintf(buf, sizeof(buf), "esp32_%04X%08X_%lu",
           (uint16_t)(mac >> 32), (uint32_t)mac, (unsigned long)(millis() / 1000));
  return String(buf);
}

static String isoUtcTimestamp() {
  struct tm timeinfo;
  time_t nowSec;
  time(&nowSec);
  if (nowSec < 1700000000L) {
    // NTP not yet synced: advance monotonic fallback epoch so timestamps stay strictly increasing
    nowSec = (time_t)(lastFallbackEpochSec + (millis() / 1000));
  }
  gmtime_r(&nowSec, &timeinfo);
  uint32_t ms = millis() % 1000;
  char buf[32];
  snprintf(buf, sizeof(buf), "%04d-%02d-%02dT%02d:%02d:%02d.%03luZ",
           timeinfo.tm_year + 1900,
           timeinfo.tm_mon + 1,
           timeinfo.tm_mday,
           timeinfo.tm_hour,
           timeinfo.tm_min,
           timeinfo.tm_sec,
           (unsigned long)ms);
  return String(buf);
}

static void ensureWifiConnected() {
  if (WiFi.status() == WL_CONNECTED) {
    wifiBackoffMs = 2000;
    return;
  }
  uint32_t nowMs = millis();
  if (nowMs - lastWifiAttemptMs < wifiBackoffMs) return;
  lastWifiAttemptMs = nowMs;

  Serial.printf("[WIFI] Connecting to %s (backoff=%lu ms)...\n",
                WIFI_SSID, (unsigned long)wifiBackoffMs);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  wifiBackoffMs = min(wifiBackoffMs * 2, (uint32_t)30000);
}

static bool postJsonPayload(const String& body) {
  if (WiFi.status() != WL_CONNECTED) return false;

  HTTPClient http;
  http.setTimeout(HTTP_TIMEOUT_MS);
  if (!http.begin(API_INGEST_URL)) {
    Serial.println("[HTTP] Failed to initialize client URL");
    return false;
  }
  http.addHeader("Content-Type", "application/json");
  if (strlen(DEVICE_API_KEY) > 0) {
    http.addHeader("X-Device-Key", DEVICE_API_KEY);
  }

  int statusCode = http.POST((uint8_t*)body.c_str(), body.length());
  String response = http.getString();
  http.end();

  if (statusCode >= 200 && statusCode < 300) {
    Serial.printf("[HTTP %d] Ingest OK: %s\n", statusCode, response.substring(0, 140).c_str());
    return true;
  }
  if (statusCode == 422 || statusCode == 400 || statusCode == 401 || statusCode == 403) {
    // Client/validation/auth error — do not retry endlessly in queue
    Serial.printf("[HTTP %d] Rejected by backend (not requeued): %s\n", statusCode, response.c_str());
    return true;
  }
  Serial.printf("[HTTP %d] Server/network failure; buffering for retry\n", statusCode);
  return false;
}

static void flushOfflineQueue() {
  String item;
  while (WiFi.status() == WL_CONNECTED && peekQueue(item)) {
    if (postJsonPayload(item)) {
      popQueue();
    } else {
      break;
    }
  }
}

static String acquireAndSerialize() {
  // 1. DHT22 (Ambient temperature & humidity)
  float tAmb = dht.readTemperature();
  float hum = dht.readHumidity();

  // 2. DS18B20 (Motor casing temperature)
  ds18b20.requestTemperatures();
  float tMotor = ds18b20.getTempCByIndex(0);
  bool dsDisconnected = (tMotor <= -126.0f || tMotor == 85.0f || isnan(tMotor));

  // 3. INA219 (Low-voltage DC bus voltage, current, power)
  float voltageV = NAN;
  float currentMa = NAN;
  float powerW = NAN;
  if (ina219Ready) {
    voltageV = ina219.getBusVoltage_V();
    currentMa = ina219.getCurrent_mA();
    if (currentMa < 0.0f && currentMa > -5.0f) currentMa = 0.0f; // zero-offset noise clamp
    powerW = ina219.getPower_mW() / 1000.0f;
  } else {
    // Attempt I2C recovery if INA219 was disconnected
    ina219Ready = ina219.begin();
  }

  // 4. SW-420 vibration count over interval
  uint32_t vibCount = 0;
  portENTER_CRITICAL(&vibMux);
  vibCount = vibPulseCount;
  vibPulseCount = 0;
  portEXIT_CRITICAL(&vibMux);

  JsonDocument doc;
  doc["timestamp"] = isoUtcTimestamp();
  doc["run_id"] = currentRunId;
  doc["source"] = "LIVE";
  doc["motor_id"] = MOTOR_ID;
  doc["device_id"] = DEVICE_ID;

  if (!isnan(tAmb)) doc["t_amb"] = round(tAmb * 100.0f) / 100.0f;
  else doc["t_amb"] = nullptr;

  if (!isnan(hum)) doc["humidity"] = round(hum * 100.0f) / 100.0f;
  else doc["humidity"] = nullptr;

  if (!dsDisconnected) doc["t_motor"] = round(tMotor * 100.0f) / 100.0f;
  else doc["t_motor"] = (tMotor <= -126.0f) ? -127.0 : 85.0; // Explicit marker for backend OUT_OF_RANGE

  if (ina219Ready && !isnan(currentMa)) doc["current_mA"] = round(currentMa * 100.0f) / 100.0f;
  else doc["current_mA"] = nullptr;

  if (ina219Ready && !isnan(voltageV)) doc["voltage_V"] = round(voltageV * 1000.0f) / 1000.0f;
  else doc["voltage_V"] = nullptr;

  if (ina219Ready && !isnan(powerW)) doc["power_W"] = round(powerW * 1000.0f) / 1000.0f;
  else doc["power_W"] = nullptr;

  doc["vibration_count"] = vibCount;
  doc["wifi_rssi"] = (WiFi.status() == WL_CONNECTED) ? WiFi.RSSI() : 0;
  doc["uptime_s"] = (uint32_t)(millis() / 1000);
  doc["firmware_version"] = FIRMWARE_VERSION;
  doc["hardware_profile"] = HARDWARE_PROFILE;

  String out;
  serializeJson(doc, out);
  return out;
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n=== GridGuard AI — ESP32 Motor Monitor Boot ===");

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  dht.begin();
  ds18b20.begin();
  ina219Ready = ina219.begin();
  if (!ina219Ready) {
    Serial.println("[WARN] INA219 not detected on I2C bus; will retry during loop");
  }

  pinMode(PIN_SW420, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_SW420), onVibrationEdge, RISING);

  currentRunId = buildRunId();
  ensureWifiConnected();
  configTime(0, 0, NTP_SERVER_PRIMARY, NTP_SERVER_SECONDARY);
  Serial.printf("[INIT] Device=%s Motor=%s Run=%s Profile=%s\n",
                DEVICE_ID, MOTOR_ID, currentRunId.c_str(), HARDWARE_PROFILE);
}

void loop() {
  ensureWifiConnected();
  flushOfflineQueue();

  uint32_t nowMs = millis();
  if (nowMs - lastSampleMs >= REPORT_INTERVAL_MS) {
    lastSampleMs = nowMs;
    String payload = acquireAndSerialize();
    Serial.println(payload);
    if (!postJsonPayload(payload)) {
      enqueuePayload(payload);
    }
  }
  delay(20);
}
