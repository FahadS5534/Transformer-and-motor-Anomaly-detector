"""Scenario CSV validator ensuring strict schema, chronology, 15-min contiguity,
range bounds, non-duplication, and 96-observation model readiness."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from .config import FROZEN_INTERVAL_MINUTES, FROZEN_WINDOW_SIZE
from .preprocessing import SequencePreprocessor, parse_timestamp, validate_numeric

REQUIRED_COLUMNS = ("timestamp", "ambient", "current", "voltage")

# Documented physical-plausibility bounds for sensor simulation validation
VALUE_BOUNDS = {
    "ambient": (-10.0, 75.0),
    "current": (0.0, 400.0),
    "voltage": (100.0, 320.0),
}


@dataclass
class ValidationReport:
    """Structured validation outcome for a prepared or generated scenario CSV."""

    valid: bool
    file_path: str
    row_count: int
    valid_window_count: int
    start_timestamp: Optional[str]
    end_timestamp: Optional[str]
    errors: List[str]
    warnings: List[str]
    stats: Dict[str, Dict[str, float]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_scenario_csv(
    csv_path: Path,
    min_observations: int = FROZEN_WINDOW_SIZE,
    expected_interval_minutes: int = FROZEN_INTERVAL_MINUTES,
    verify_preprocessing: bool = True,
) -> ValidationReport:
    """Run all required structural, temporal, range, and preprocessing checks."""
    errors: List[str] = []
    warnings: List[str] = []

    if not csv_path.exists():
        return ValidationReport(
            valid=False,
            file_path=str(csv_path),
            row_count=0,
            valid_window_count=0,
            start_timestamp=None,
            end_timestamp=None,
            errors=[f"File does not exist: {csv_path}"],
            warnings=[],
            stats={},
        )

    try:
        df = pd.read_csv(csv_path)
    except Exception as exc:
        return ValidationReport(
            valid=False,
            file_path=str(csv_path),
            row_count=0,
            valid_window_count=0,
            start_timestamp=None,
            end_timestamp=None,
            errors=[f"Failed to read CSV: {exc}"],
            warnings=[],
            stats={},
        )

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {missing_cols}")
        return ValidationReport(
            valid=False,
            file_path=str(csv_path),
            row_count=len(df),
            valid_window_count=0,
            start_timestamp=None,
            end_timestamp=None,
            errors=errors,
            warnings=warnings,
            stats={},
        )

    row_count = len(df)
    if row_count < min_observations:
        errors.append(
            f"Insufficient observations: got {row_count}, need at least {min_observations} for 96-step window."
        )

    # Timestamp parsing & ordering & 15-min interval checks
    parsed_ts = [parse_timestamp(v) for v in df["timestamp"]]
    bad_ts_idx = [i for i, t in enumerate(parsed_ts) if t is None]
    if bad_ts_idx:
        errors.append(f"Unparseable timestamps at rows (first 5): {bad_ts_idx[:5]}")

    if not bad_ts_idx and row_count >= 2:
        for i in range(1, row_count):
            delta_sec = (parsed_ts[i] - parsed_ts[i - 1]).total_seconds()  # type: ignore[operator]
            if delta_sec <= 0:
                errors.append(
                    f"Non-ascending or duplicate timestamp at row {i}: {parsed_ts[i-1]} -> {parsed_ts[i]}"
                )
                break
            if int(round(delta_sec)) != expected_interval_minutes * 60:
                errors.append(
                    f"Interval violation at row {i}: {delta_sec/60:.2f} min (expected {expected_interval_minutes} min)"
                )
                break

    # Numeric validity and range bounds
    stats: Dict[str, Dict[str, float]] = {}
    for col in ("ambient", "current", "voltage"):
        vals: List[float] = []
        for idx, raw_v in enumerate(df[col]):
            num = validate_numeric(raw_v)
            if num is None:
                errors.append(f"Invalid/missing numeric value in '{col}' at row {idx}: {raw_v}")
                break
            lo, hi = VALUE_BOUNDS[col]
            if not (lo <= num <= hi):
                errors.append(
                    f"Value out of documented bounds [{lo}, {hi}] in '{col}' at row {idx}: {num}"
                )
                break
            vals.append(num)
        if len(vals) == row_count and vals:
            s = pd.Series(vals)
            stats[col] = {
                "min": round(float(s.min()), 3),
                "mean": round(float(s.mean()), 3),
                "max": round(float(s.max()), 3),
            }

    # Duplicate-row / constant-flatline detection
    if not errors:
        dup_ts = df["timestamp"].duplicated().sum()
        if dup_ts > 0:
            errors.append(f"Detected {dup_ts} duplicate timestamps.")
        exact_sensor_dups = df[["ambient", "current", "voltage"]].duplicated().sum()
        # Allow occasional natural coincidences in long series, but reject fabricated repetition
        if row_count > 10 and exact_sensor_dups >= row_count * 0.5:
            errors.append(
                f"Excessive identical sensor rows ({exact_sensor_dups}/{row_count}); possible artificial row duplication."
            )
        # Check for consecutive identical sensor tuples >= 12 steps (3 hours flatline)
        tuples = list(zip(df["ambient"], df["current"], df["voltage"]))
        max_run = 1
        cur_run = 1
        for i in range(1, len(tuples)):
            if tuples[i] == tuples[i - 1]:
                cur_run += 1
                max_run = max(max_run, cur_run)
            else:
                cur_run = 1
        if max_run >= 12:
            errors.append(
                f"Detected {max_run} consecutive identical sensor observations; rows must not be artificially repeated."
            )

    # Verify exact preprocessing compatibility and 96-observation readiness
    valid_window_count = 0
    if not errors and verify_preprocessing:
        preproc = SequencePreprocessor()
        for _, row in df.iterrows():
            _, err = preproc.ingest(row["timestamp"], row["ambient"], row["current"], row["voltage"])
            if err is not None:
                errors.append(f"Preprocessing rejected observation {row['timestamp']}: {err}")
                break
            if preproc.is_ready:
                arr = preproc.build_model_input()
                if arr is None or arr.shape != (1, FROZEN_WINDOW_SIZE, 3):
                    errors.append("Failed to construct valid (1, 96, 3) scaled tensor.")
                    break
                valid_window_count += 1
        if valid_window_count == 0 and not errors:
            errors.append("Scenario produced 0 valid 96-observation model windows.")

    start_ts = parsed_ts[0].isoformat() if parsed_ts and parsed_ts[0] else None
    end_ts = parsed_ts[-1].isoformat() if parsed_ts and parsed_ts[-1] else None

    return ValidationReport(
        valid=len(errors) == 0,
        file_path=str(csv_path),
        row_count=row_count,
        valid_window_count=valid_window_count,
        start_timestamp=start_ts,
        end_timestamp=end_ts,
        errors=errors,
        warnings=warnings,
        stats=stats,
    )
