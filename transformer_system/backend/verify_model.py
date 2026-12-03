"""Verification script reproducing saved evaluation outputs on the frozen LSTM Autoencoder."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("KERAS_BACKEND", "numpy")

import numpy as np
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import (  # noqa: E402
    FROZEN_ANOMALY_THRESHOLD,
    FROZEN_METRICS_PATH,
    FROZEN_SPLIT_MANIFEST_PATH,
    FROZEN_TEST_RESULTS_PATH,
    HISTORICAL_DATASET_PATH,
)
from app.model_service import FrozenLSTMModelService  # noqa: E402
from app.preprocessing import SequencePreprocessor  # noqa: E402


def load_historical_dataset() -> pd.DataFrame:
    """Load read-only historical CSV defensively (handles header typo & malformed row)."""
    df = pd.read_csv(HISTORICAL_DATASET_PATH)
    # Normalize first column (' cleaDeviceTimeStamp' -> 'timestamp')
    cols = list(df.columns)
    cols[0] = "timestamp"
    df.columns = cols
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["temperature_num"] = pd.to_numeric(df["temperature"], errors="coerce")
    df["current_num"] = pd.to_numeric(df["current"], errors="coerce")
    df["voltage_num"] = pd.to_numeric(df["voltage"], errors="coerce")
    return df.sort_values("timestamp_dt").reset_index(drop=True)


def extract_split_windows(split_assignment: str, df: pd.DataFrame, manifest: list[dict]):
    """Build contiguous 96-step windows for either 'VALIDATION' or 'TEST' months."""
    preproc = SequencePreprocessor()
    windows = []
    meta_rows = []

    for entry in manifest:
        if not entry.get("eligible") or entry.get("holdout_assignment") != split_assignment:
            continue
        if split_assignment == "TEST":
            start_ts = pd.Timestamp(entry["test_start"])
            end_ts = pd.Timestamp(entry["test_end"])
        else:
            start_ts = pd.Timestamp(entry["validation_start"])
            end_ts = pd.Timestamp(entry["validation_end"])

        sub = df[(df["timestamp_dt"] >= start_ts) & (df["timestamp_dt"] <= end_ts)]
        preproc.reset()
        for _, row in sub.iterrows():
            step, err = preproc.ingest(
                row["timestamp_dt"].to_pydatetime(),
                row["temperature_num"],
                row["current_num"],
                row["voltage_num"],
            )
            if err is None and preproc.is_ready:
                arr = preproc.build_model_input()[0]  # (96, 3)
                w_start, w_end = preproc.get_window_bounds()
                windows.append(arr)
                meta_rows.append(
                    {
                        "month": entry["month"],
                        "window_start": w_start.strftime("%Y-%m-%d %H:%M:%S"),
                        "window_end": w_end.strftime("%Y-%m-%d %H:%M:%S"),
                        "temperature_deviation": step.temperature_deviation,
                        "expected_temperature": step.expected_temperature,
                    }
                )

    return np.array(windows, dtype=np.float32), meta_rows


def main() -> int:
    model_service = FrozenLSTMModelService()
    df = load_historical_dataset()
    with open(FROZEN_SPLIT_MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    with open(FROZEN_METRICS_PATH, "r", encoding="utf-8") as f:
        saved_metrics = json.load(f)

    saved_test_df = pd.read_csv(FROZEN_TEST_RESULTS_PATH)

    print("1. Verifying TEST split reproduction against final_test_results.csv...")
    x_test, test_meta = extract_split_windows("TEST", df, manifest)
    preds = model_service.predict_batch(x_test)

    fresh_df = pd.DataFrame(
        [
            {
                "window_start": m["window_start"],
                "window_end": m["window_end"],
                "fresh_temp_err": p["temperature_error"],
                "fresh_curr_err": p["current_error"],
                "fresh_volt_err": p["voltage_error"],
                "fresh_rec_err": p["reconstruction_error"],
                "fresh_is_anomaly": p["is_anomaly"],
                "fresh_dominant": p["dominant_signal"],
            }
            for m, p in zip(test_meta, preds)
        ]
    )

    merged = pd.merge(
        saved_test_df,
        fresh_df,
        on=["window_start", "window_end"],
        how="inner",
    )

    print(f"   Saved test rows:  {len(saved_test_df)}")
    print(f"   Fresh test rows:  {len(fresh_df)}")
    print(f"   Matched windows:  {len(merged)}")

    rec_diff = np.abs(merged["reconstruction_error"] - merged["fresh_rec_err"])
    temp_diff = np.abs(merged["temperature_error"] - merged["fresh_temp_err"])
    curr_diff = np.abs(merged["current_error"] - merged["fresh_curr_err"])
    volt_diff = np.abs(merged["voltage_error"] - merged["fresh_volt_err"])

    anom_match = (merged["is_anomaly"] == merged["fresh_is_anomaly"]).mean()
    dom_match = (merged["dominant_anomalous_signal"] == merged["fresh_dominant"]).mean()

    print(f"   Max |rec_err diff|:  {rec_diff.max():.10f}")
    print(f"   Mean |rec_err diff|: {rec_diff.mean():.10f}")
    print(f"   Max |temp_err diff|: {temp_diff.max():.10f}")
    print(f"   Max |curr_err diff|: {curr_diff.max():.10f}")
    print(f"   Max |volt_err diff|: {volt_diff.max():.10f}")
    print(f"   Anomaly match rate:  {anom_match * 100:.2f}% ({int((merged['is_anomaly'] == merged['fresh_is_anomaly']).sum())}/{len(merged)})")
    print(f"   Dominant match rate: {dom_match * 100:.2f}% ({int((merged['dominant_anomalous_signal'] == merged['fresh_dominant']).sum())}/{len(merged)})")

    print("\n2. Verifying VALIDATION split 95th percentile threshold...")
    x_val, _ = extract_split_windows("VALIDATION", df, manifest)
    val_preds = model_service.predict_batch(x_val)
    val_errors = np.array([p["reconstruction_error"] for p in val_preds])
    val_95 = float(np.percentile(val_errors, 95))
    print(f"   Validation windows:   {len(val_errors)} (saved: {saved_metrics['validation_windows']})")
    print(f"   Fresh val mean error: {val_errors.mean():.10f} (saved: {saved_metrics['normal_validation_mean']:.10f})")
    print(f"   Fresh val 95th pct:   {val_95:.10f} (frozen: {FROZEN_ANOMALY_THRESHOLD:.10f})")

    assert len(merged) == len(saved_test_df), "Window count mismatch!"
    assert rec_diff.max() < 1e-4, f"Reconstruction error drift too large: {rec_diff.max()}"
    assert anom_match == 1.0, "Anomaly decision mismatch!"
    assert dom_match == 1.0, "Dominant signal mismatch!"
    print("\nALL FROZEN MODEL VERIFICATION CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
