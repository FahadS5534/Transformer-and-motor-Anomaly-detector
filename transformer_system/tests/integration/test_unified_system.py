from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import create_app  # noqa: E402
from app.motor.baseline import baseline_store  # noqa: E402
from app.motor.database import (  # noqa: E402
    create_motor_engine,
    ensure_motor_schema,
    get_motor_db,
    set_session_factory_override,
)
from app.motor.validity import clear_sensor_histories  # noqa: E402


@pytest.fixture()
def unified_client(tmp_path):
    db_file = tmp_path / "unified_motor.db"
    engine = create_motor_engine(db_file)
    ensure_motor_schema(engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    set_session_factory_override(Session)

    app = create_app(generate_reports_on_startup=False)

    def _override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_motor_db] = _override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    set_session_factory_override(None)
    engine.dispose()
    for src in ("LIVE", "DUMMY", "SIMULATION", "RECORDED", "REPLAY"):
        clear_sensor_histories("motor-A", src)
        baseline_store.clear_source("motor-A", src)


def test_motor_and_transformer_coexist_without_interference(unified_client):
    client = unified_client

    # 1. Verify transformer health, scenarios, and frozen threshold remain intact
    tx_health = client.get("/api/v1/health")
    assert tx_health.status_code == 200
    assert tx_health.json()["frozen_model"]["threshold"] == 0.24316641199165895
    assert tx_health.json()["model_loaded"] is True

    tx_scenarios = client.get("/api/v1/scenarios")
    assert tx_scenarios.status_code == 200
    assert tx_scenarios.json()["prepared_count"] == 20

    # 2. Ingest motor LIVE reading triggering R2 warning/critical after persistence
    base_ts = datetime.now(timezone.utc) - timedelta(seconds=20)
    for i in range(4):
        resp = client.post(
            "/api/v1/motor/ingest",
            json={
                "timestamp": (base_ts + timedelta(seconds=i * 2)).isoformat(),
                "run_id": "unified-motor-run",
                "source": "LIVE",
                "motor_id": "motor-A",
                "device_id": "esp32-unified",
                "t_amb": 43.0 + i * 0.05,
                "humidity": 55.0 + i * 0.1,
                "t_motor": 65.0 + i * 0.2,
                "current_mA": 2100.0 + i * 5.0,
                "voltage_V": 12.1 + i * 0.01,
                "vibration_count": 4,
            },
        )
        assert resp.status_code == 200
    assert resp.json()["health"]["score"] < 100.0
    assert len(client.get("/api/v1/motor/alerts?motor_id=motor-A&source=LIVE").json()) >= 1

    # 3. Run Transformer replay CASE_01 at Fast speed concurrently/independently
    tx_start = client.post("/api/v1/replay/start", json={"case_id": "CASE_01", "speed": "Fast"})
    assert tx_start.status_code == 200

    deadline = time.time() + 15.0
    tx_done = None
    while time.time() < deadline:
        st = client.get("/api/v1/replay/status?include_history=false").json()
        if st["status"] == "completed":
            tx_done = st
            break
        time.sleep(0.1)
    assert tx_done is not None
    assert tx_done["processed_observations"] == 192
    assert tx_done["model_ready"] is True

    # 4. Unified overview reports both modules cleanly
    uni = client.get("/api/v1/unified/overview?motor_id=motor-A&motor_source=LIVE")
    assert uni.status_code == 200
    body = uni.json()
    assert body["transformer"]["replay_status"] == "completed"
    assert body["motor"]["motor_id"] == "motor-A"
    assert body["motor"]["online"] is True

    # Reset transformer replay cleanly
    assert client.post("/api/v1/replay/reset").status_code == 200
