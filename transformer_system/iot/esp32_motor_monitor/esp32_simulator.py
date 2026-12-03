"""Hardware-free ESP32 IoT HTTP client simulator for end-to-end LIVE ingestion verification."""

from __future__ import annotations

import argparse
import math
import random
import time
from datetime import datetime, timezone

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate an ESP32 Motor Monitor sending LIVE telemetry")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/motor/ingest")
    parser.add_argument("--motor-id", default="motor-A")
    parser.add_argument("--device-id", default="esp32-motor-A")
    parser.add_argument("--api-key", default="")
    parser.add_argument("--profile", default="dc_bench_12v")
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--fault", choices=["none", "ds18b20_unplugged", "overtemp", "nan_dht22"], default="none")
    args = parser.parse_args()

    run_id = f"esp32_sim_{int(time.time())}"
    headers = {"Content-Type": "application/json"}
    if args.api_key:
        headers["X-Device-Key"] = args.api_key

    with httpx.Client(timeout=5.0) as client:
        for step in range(args.count):
            t_amb = 29.5 + 0.3 * math.sin(step / 5.0) + random.uniform(-0.1, 0.1)
            hum = 54.0 + random.uniform(-0.5, 0.5)
            t_motor = 38.0 + min(12.0, step * 0.4) + random.uniform(-0.1, 0.1)
            current_mA = 1150.0 + random.uniform(-12.0, 12.0)
            voltage_V = 12.04 + random.uniform(-0.04, 0.04)

            if args.fault == "ds18b20_unplugged" and step >= 3:
                t_motor = -127.0
            elif args.fault == "overtemp" and step >= 3:
                t_motor = 86.5 + step * 0.1
            elif args.fault == "nan_dht22" and step >= 3:
                t_amb = None  # type: ignore[assignment]

            payload = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "run_id": run_id,
                "source": "LIVE",
                "motor_id": args.motor_id,
                "device_id": args.device_id,
                "t_amb": round(t_amb, 2) if t_amb is not None else None,
                "humidity": round(hum, 2),
                "t_motor": round(t_motor, 2),
                "current_mA": round(current_mA, 2),
                "voltage_V": round(voltage_V, 3),
                "power_W": round(voltage_V * current_mA / 1000.0, 3),
                "vibration_count": random.randint(1, 5),
                "wifi_rssi": -58 + random.randint(-3, 3),
                "uptime_s": int((step + 1) * args.interval),
                "firmware_version": "1.0.0-sim",
                "hardware_profile": args.profile,
            }

            resp = client.post(args.url, json=payload, headers=headers)
            print(f"[{step + 1}/{args.count}] HTTP {resp.status_code}: {resp.text[:160]}")
            if step + 1 < args.count:
                time.sleep(args.interval)


if __name__ == "__main__":
    main()
