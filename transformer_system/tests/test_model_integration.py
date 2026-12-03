"""Tests for frozen LSTM Autoencoder integration, preprocessing, and verification."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import (  # noqa: E402
    FROZEN_ANOMALY_THRESHOLD,
    FROZEN_FEATURES,
    FROZEN_TEST_RESULTS_PATH,
    FROZEN_WINDOW_SIZE,
    HISTORICAL_DATASET_PATH,
)
from app.model_service import FrozenLSTMModelService  # noqa: E402
from app.preprocessing import SequencePreprocessor  # noqa: E402


def test_frozen_model_and_scaler_load():
    svc = FrozenLSTMModelService()
    assert svc.is_loaded
    assert svc.threshold == FROZEN_ANOMALY_THRESHOLD
    assert svc.metadata["ai_features"] == list(FROZEN_FEATURES)

    pre = SequencePreprocessor()
    assert pre.feature_names() == ("temperature_deviation", "current", "voltage")
    assert len(pre.scaler.mean_) == 3
    assert len(pre.scaler.scale_) == 3


def test_seasonal_baseline_lookup_and_fallback():
    pre = SequencePreprocessor()
    # Month 8 is supported -> 29.0
    exp_aug, sup_aug = pre.baseline.lookup(datetime(2019, 8, 15, 12, 0))
    assert exp_aug == 29.0
    assert sup_aug is True

    # Month 5 is not in training months -> fallback to overall median 27.0
    exp_may, sup_may = pre.baseline.lookup(datetime(2020, 5, 1, 12, 0))
    assert exp_may == 27.0
    assert sup_may is False


def test_insufficient_history_and_no_timestamp_feature():
    svc = FrozenLSTMModelService()
    pre = SequencePreprocessor()
    start = datetime(2019, 10, 1, 0, 0)
    for i in range(95):
        ts = start + timedelta(minutes=15 * i)
        step, err = pre.ingest(ts, 28.0 + (i % 5) * 0.2, 80.0 + i * 0.1, 240.0)
        assert err is None and step is not None

    out_95 = svc.predict_window(pre)
    assert out_95["status"] == "insufficient_history"
    assert out_95["model_ready"] is False
    assert out_95["valid_observation_count"] == 95
    assert out_95["reconstruction_error"] is None
    assert out_95["is_anomaly"] is None

    # 96th observation unlocks model inference with exact shape (1, 96, 3)
    ts96 = start + timedelta(minutes=15 * 95)
    pre.ingest(ts96, 28.5, 89.5, 240.0)
    tensor = pre.build_model_input()
    assert tensor is not None and tensor.shape == (1, FROZEN_WINDOW_SIZE, 3)

    out_96 = svc.predict_window(pre)
    assert out_96["model_ready"] is True
    assert out_96["valid_observation_count"] == 96
    assert isinstance(out_96["reconstruction_error"], float)
    assert isinstance(out_96["is_anomaly"], bool)


def test_timestamp_gap_resets_sequence_buffer():
    pre = SequencePreprocessor()
    start = datetime(2019, 10, 1, 0, 0)
    for i in range(90):
        pre.ingest(start + timedelta(minutes=15 * i), 27.0, 75.0, 240.0)
    assert pre.valid_count == 90

    # Introduce 30-minute gap (skip one 15-min interval)
    gap_ts = start + timedelta(minutes=15 * 91)
    step, err = pre.ingest(gap_ts, 27.0, 75.0, 240.0)
    assert err is None
    assert step is not None and step.gap_reset is True
    assert pre.valid_count == 1
    assert pre.is_ready is False


def test_reproduce_saved_test_results_sample():
    svc = FrozenLSTMModelService()
    df = pd.read_csv(HISTORICAL_DATASET_PATH)
    cols = list(df.columns)
    cols[0] = "timestamp"
    df.columns = cols
    df["ts"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["temperature"] = pd.to_numeric(df["temperature"], errors="coerce")
    df["current"] = pd.to_numeric(df["current"], errors="coerce")
    df["voltage"] = pd.to_numeric(df["voltage"], errors="coerce")

    saved = pd.read_csv(FROZEN_TEST_RESULTS_PATH)
    # Test first 10 saved windows in August (2019-08-26 17:00:00 ..)
    aug_sub = df[
        (df["ts"] >= pd.Timestamp("2019-08-26 17:00:00"))
        & (df["ts"] <= pd.Timestamp("2019-08-27 19:00:00"))
    ].sort_values("ts")

    pre = SequencePreprocessor()
    reproduced = []
    for _, r in aug_sub.iterrows():
        pre.ingest(r["ts"].to_pydatetime(), r["temperature"], r["current"], r["voltage"])
        if pre.is_ready:
            res = svc.predict_window(pre)
            reproduced.append(res)

    assert len(reproduced) == 10
    for i, res in enumerate(reproduced):
        row = saved.iloc[i]
        assert abs(res["reconstruction_error"] - float(row["reconstruction_error"])) < 1e-5
        assert res["is_anomaly"] == bool(row["is_anomaly"])
        assert res["dominant_signal"] == str(row["dominant_anomalous_signal"])
