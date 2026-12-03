"""Exact frozen preprocessing pipeline for the LSTM Autoencoder.

Implements:
- Monthly seasonal baseline temperature lookup with `< 96` train-count fallback.
- Strict 15-minute chronological contiguity checks (buffer reset on gaps or invalid rows).
- Exact feature order: ["temperature_deviation", "current", "voltage"].
- Zero row duplication or missing-value fabrication.
"""

from __future__ import annotations

import json
import math
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple

import joblib
import numpy as np

from .config import (
    FROZEN_BASELINE_PATH,
    FROZEN_FEATURES,
    FROZEN_INTERVAL_MINUTES,
    FROZEN_SCALER_PATH,
    FROZEN_WINDOW_SIZE,
)


@dataclass(frozen=True)
class RawObservation:
    """Single validated raw sensor observation (timestamp is metadata, not a model feature)."""

    timestamp: datetime
    ambient: float
    current: float
    voltage: float


@dataclass(frozen=True)
class PreprocessedStep:
    """Preprocessed single-step metadata and unscaled 3-feature vector."""

    timestamp: datetime
    ambient: float
    expected_temperature: float
    temperature_deviation: float
    current: float
    voltage: float
    seasonal_baseline_supported: bool
    gap_reset: bool


class SeasonalBaseline:
    """Seasonal monthly median temperature baseline loaded read-only from frozen JSON."""

    def __init__(self, baseline_path: Path = FROZEN_BASELINE_PATH) -> None:
        with open(baseline_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.monthly_train_medians: Dict[int, float] = {
            int(k): float(v) for k, v in data["monthly_train_medians"].items()
        }
        self.valid_train_counts: Dict[int, int] = {
            int(k): int(v) for k, v in data["valid_train_counts"].items()
        }
        self.supported_months: set[int] = {int(m) for m in data.get("supported_months", [])}
        self.overall_median: float = float(data["overall_train_temperature_median"])
        self.min_train_count: int = 96

    def lookup(self, ts: datetime) -> Tuple[float, bool]:
        """Return (expected_temperature, seasonal_baseline_supported) for observation month."""
        month = ts.month
        count = self.valid_train_counts.get(month, 0)
        if month in self.monthly_train_medians and count >= self.min_train_count:
            return self.monthly_train_medians[month], True
        return self.overall_median, False


def parse_timestamp(value: Any) -> Optional[datetime]:
    """Parse ISO or YYYY-MM-DD HH:MM:SS timestamp safely."""
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(s, fmt)
            except ValueError:
                continue
    return None


def validate_numeric(value: Any) -> Optional[float]:
    """Convert to finite float or return None if NaN/inf/non-numeric."""
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return num


_SCALER_CACHE: Dict[Path, Any] = {}
_BASELINE_CACHE: Dict[Path, SeasonalBaseline] = {}


def _get_cached_scaler(scaler_path: Path) -> Any:
    if scaler_path not in _SCALER_CACHE:
        _SCALER_CACHE[scaler_path] = joblib.load(scaler_path)
    return _SCALER_CACHE[scaler_path]


def _get_cached_baseline(baseline_path: Path) -> SeasonalBaseline:
    if baseline_path not in _BASELINE_CACHE:
        _BASELINE_CACHE[baseline_path] = SeasonalBaseline(baseline_path)
    return _BASELINE_CACHE[baseline_path]


class SequencePreprocessor:
    """Maintains a strict 96-step contiguous 15-minute observation window and scales features."""

    def __init__(
        self,
        scaler_path: Path = FROZEN_SCALER_PATH,
        baseline_path: Path = FROZEN_BASELINE_PATH,
        window_size: int = FROZEN_WINDOW_SIZE,
        interval_minutes: int = FROZEN_INTERVAL_MINUTES,
    ) -> None:
        self.scaler = _get_cached_scaler(scaler_path)
        self.baseline = _get_cached_baseline(baseline_path)
        self.window_size = window_size
        self.expected_delta = timedelta(minutes=interval_minutes)
        self._buffer: Deque[PreprocessedStep] = deque(maxlen=window_size)
        self._last_timestamp: Optional[datetime] = None

    def reset(self) -> None:
        """Clear observation buffer and last timestamp."""
        self._buffer.clear()
        self._last_timestamp = None

    @property
    def valid_count(self) -> int:
        return len(self._buffer)

    @property
    def is_ready(self) -> bool:
        return len(self._buffer) == self.window_size

    @property
    def buffer_steps(self) -> List[PreprocessedStep]:
        return list(self._buffer)

    def ingest(self, timestamp: Any, ambient: Any, current: Any, voltage: Any) -> Tuple[Optional[PreprocessedStep], Optional[str]]:
        """Validate and ingest a single observation.

        Returns:
            (step, error_reason). If error_reason is not None, buffer is reset if needed
            and no observation is fabricated.
        """
        ts = parse_timestamp(timestamp)
        amb_val = validate_numeric(ambient)
        cur_val = validate_numeric(current)
        volt_val = validate_numeric(voltage)

        if ts is None or amb_val is None or cur_val is None or volt_val is None:
            # Invalid/missing reading breaks contiguity: reset sequence buffer
            self.reset()
            return None, "invalid_or_missing_observation"

        gap_reset = False
        if self._last_timestamp is not None:
            delta = ts - self._last_timestamp
            if delta <= timedelta(0):
                # Non-chronological or duplicate timestamp breaks sequence contiguity
                self.reset()
                gap_reset = True
            elif delta != self.expected_delta:
                # Timestamp gap != 15 min: reset buffer, current valid point starts fresh window
                self.reset()
                gap_reset = True

        expected_temp, supported = self.baseline.lookup(ts)
        temp_dev = amb_val - expected_temp

        step = PreprocessedStep(
            timestamp=ts,
            ambient=amb_val,
            expected_temperature=expected_temp,
            temperature_deviation=temp_dev,
            current=cur_val,
            voltage=volt_val,
            seasonal_baseline_supported=supported,
            gap_reset=gap_reset,
        )
        self._buffer.append(step)
        self._last_timestamp = ts
        return step, None

    def build_model_input(self) -> Optional[np.ndarray]:
        """Return scaled (1, 96, 3) float32 array if buffer has 96 contiguous valid steps."""
        if len(self._buffer) < self.window_size:
            return None

        # Exact feature order: ["temperature_deviation", "current", "voltage"]
        # Timestamp is NEVER passed as a model feature.
        raw_matrix = np.array(
            [
                [step.temperature_deviation, step.current, step.voltage]
                for step in self._buffer
            ],
            dtype=np.float64,
        )
        scaled = self.scaler.transform(raw_matrix).astype(np.float32)
        return np.expand_dims(scaled, axis=0)

    def get_window_bounds(self) -> Tuple[Optional[datetime], Optional[datetime]]:
        if not self._buffer:
            return None, None
        return self._buffer[0].timestamp, self._buffer[-1].timestamp

    def feature_names(self) -> Tuple[str, str, str]:
        return FROZEN_FEATURES
