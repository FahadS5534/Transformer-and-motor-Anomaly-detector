"""Tests for Layer 2 LSTM Autoencoder detection."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import PREPARED_SCENARIOS_DIR  # noqa: E402
from app.layer2_anomaly import Layer2AnomalyDetector  # noqa: E402
from app.scenario_generator import ensure_prepared_scenarios  # noqa: E402


def test_layer2_no_inference_before_96_and_normal_vs_anomaly():
    ensure_prepared_scenarios()
    det = Layer2AnomalyDetector(case_id="CASE_01")

    df_norm = pd.read_csv(PREPARED_SCENARIOS_DIR / "case_01_normal.csv")
    for i, row in df_norm.iloc[:95].iterrows():
        out = det.process_observation(row["timestamp"], row["ambient"], row["current"], row["voltage"])
        assert out["model_ready"] is False
        assert out["reconstruction_error"] is None
        assert out["is_anomaly"] is None
        assert f"{i + 1}/96" in out["message"]

    # Complete rest of normal scenario
    for _, row in df_norm.iloc[95:].iterrows():
        out = det.process_observation(row["timestamp"], row["ambient"], row["current"], row["voltage"])
        assert out["model_ready"] is True
        assert out["is_anomaly"] is False
        assert out["dominant_signal"] in ("temperature_deviation", "current", "voltage")

    # Test severe overheating scenario (case_05) triggers genuine anomaly with temperature_deviation
    det.reset(case_id="CASE_05")
    df_hot = pd.read_csv(PREPARED_SCENARIOS_DIR / "case_05_sustained_overheating.csv")
    anomalies = []
    for _, row in df_hot.iterrows():
        out = det.process_observation(row["timestamp"], row["ambient"], row["current"], row["voltage"])
        if out["model_ready"] and out["is_anomaly"]:
            anomalies.append(out)

    assert len(anomalies) > 0
    assert anomalies[-1]["dominant_signal"] == "temperature_deviation"
