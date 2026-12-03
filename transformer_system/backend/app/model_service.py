"""Frozen LSTM Autoencoder model loader, inference, and integrity verification.

Loads `final_lstm_autoencoder.keras` read-only:
- Uses `keras.saving.load_model` directly when a Keras runtime backend (TensorFlow,
  PyTorch, or JAX) is available on the host.
- Falls back cleanly to reading the exact `config.json` + `model.weights.h5` tensors
  from the `.keras` archive via `h5py` and executing the exact float32 LSTM
  Autoencoder forward pass in NumPy on platforms without TensorFlow/JAX wheels
  (such as Windows ARM64 Python 3.14).
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import h5py
import numpy as np

from .config import (
    FROZEN_ANOMALY_THRESHOLD,
    FROZEN_EXTREME_VOLTAGE_V,
    FROZEN_FEATURES,
    FROZEN_METADATA_PATH,
    FROZEN_MODEL_PATH,
    FROZEN_WINDOW_SIZE,
)
from .preprocessing import SequencePreprocessor


def _sigmoid(x: np.ndarray) -> np.ndarray:
    x_clip = np.clip(x, -88.0, 88.0)
    return (1.0 / (1.0 + np.exp(-x_clip))).astype(np.float32)


def _run_keras_lstm_layer(
    x: np.ndarray,
    kernel: np.ndarray,
    recurrent_kernel: np.ndarray,
    bias: np.ndarray,
    units: int,
    return_sequences: bool,
) -> np.ndarray:
    """Exact Keras LSTM forward pass (gate order: i, f, c, o; tanh + hard/sigmoid)."""
    batch_size, timesteps, _ = x.shape
    h = np.zeros((batch_size, units), dtype=np.float32)
    c = np.zeros((batch_size, units), dtype=np.float32)

    # Precompute input projection across all timesteps for speed: (B, T, 4*U)
    z_x = np.matmul(x, kernel) + bias
    outputs = np.empty((batch_size, timesteps, units), dtype=np.float32) if return_sequences else None

    for t in range(timesteps):
        z = z_x[:, t, :] + np.matmul(h, recurrent_kernel)
        i = _sigmoid(z[:, :units])
        f = _sigmoid(z[:, units : 2 * units])
        c_cand = np.tanh(z[:, 2 * units : 3 * units])
        o = _sigmoid(z[:, 3 * units :])
        c = f * c + i * c_cand
        h = o * np.tanh(c)
        if return_sequences and outputs is not None:
            outputs[:, t, :] = h

    return outputs if return_sequences and outputs is not None else h


class _KerasArchiveNumpyRunner:
    """Executes the frozen Sequential LSTM Autoencoder directly from the .keras archive."""

    def __init__(self, model_path: Path) -> None:
        with zipfile.ZipFile(model_path, "r") as zf:
            config = json.loads(zf.read("config.json").decode("utf-8"))
            weights_bytes = zf.read("model.weights.h5")

        self.config = config
        layers_cfg = config["config"]["layers"]
        self.input_shape = tuple(layers_cfg[0]["config"]["batch_shape"])

        # Extract weights from model.weights.h5 inside .keras archive
        with tempfile.NamedTemporaryFile(suffix=".h5", delete=False) as tmp:
            tmp.write(weights_bytes)
            tmp_path = tmp.name

        try:
            with h5py.File(tmp_path, "r") as hf:
                self.layers_spec: List[Dict[str, Any]] = []
                for layer_cfg in layers_cfg[1:]:
                    cls_name = layer_cfg["class_name"]
                    l_name = layer_cfg["config"]["name"]
                    if cls_name == "LSTM":
                        v = hf["layers"][l_name]["cell"]["vars"]
                        self.layers_spec.append(
                            {
                                "type": "LSTM",
                                "name": l_name,
                                "units": int(layer_cfg["config"]["units"]),
                                "return_sequences": bool(layer_cfg["config"]["return_sequences"]),
                                "kernel": np.array(v["0"], dtype=np.float32),
                                "recurrent_kernel": np.array(v["1"], dtype=np.float32),
                                "bias": np.array(v["2"], dtype=np.float32),
                            }
                        )
                    elif cls_name == "RepeatVector":
                        self.layers_spec.append(
                            {
                                "type": "RepeatVector",
                                "name": l_name,
                                "n": int(layer_cfg["config"]["n"]),
                            }
                        )
                    elif cls_name == "TimeDistributed":
                        inner_cfg = layer_cfg["config"]["layer"]["config"]
                        v = hf["layers"][l_name]["layer"]["vars"]
                        self.layers_spec.append(
                            {
                                "type": "TimeDistributedDense",
                                "name": l_name,
                                "activation": inner_cfg.get("activation", "linear"),
                                "kernel": np.array(v["0"], dtype=np.float32),
                                "bias": np.array(v["1"], dtype=np.float32),
                            }
                        )
                    else:
                        raise ValueError(f"Unsupported layer class in frozen archive: {cls_name}")
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    def predict(self, x: np.ndarray, verbose: int = 0) -> np.ndarray:
        out = x.astype(np.float32, copy=False)
        for spec in self.layers_spec:
            ltype = spec["type"]
            if ltype == "LSTM":
                out = _run_keras_lstm_layer(
                    out,
                    kernel=spec["kernel"],
                    recurrent_kernel=spec["recurrent_kernel"],
                    bias=spec["bias"],
                    units=spec["units"],
                    return_sequences=spec["return_sequences"],
                )
            elif ltype == "RepeatVector":
                out = np.repeat(out[:, np.newaxis, :], spec["n"], axis=1)
            elif ltype == "TimeDistributedDense":
                out = np.matmul(out, spec["kernel"]) + spec["bias"]
                if spec["activation"] == "relu":
                    out = np.maximum(out, 0.0)
        return out


@dataclass
class FrozenModelArtifacts:
    """Loaded frozen model artifacts and metadata."""

    model: Any
    runtime_backend: str
    metadata: Dict[str, Any]
    threshold: float
    window_size: int
    features: Tuple[str, str, str]


class FrozenLSTMModelService:
    """Read-only wrapper around the frozen Keras LSTM Autoencoder."""

    def __init__(
        self,
        model_path: Path = FROZEN_MODEL_PATH,
        metadata_path: Path = FROZEN_METADATA_PATH,
    ) -> None:
        self.model_path = model_path
        self.metadata_path = metadata_path
        self._artifacts: Optional[FrozenModelArtifacts] = None
        self.load()

    def _try_load_keras_native(self) -> Optional[Tuple[Any, str]]:
        """Attempt standard keras.saving.load_model if a full Keras backend is available."""
        for candidate_backend in ("tensorflow", "torch", "jax"):
            try:
                __import__(candidate_backend)
                os.environ["KERAS_BACKEND"] = candidate_backend
                import keras

                model = keras.saving.load_model(self.model_path, compile=False)
                return model, f"keras:{candidate_backend}"
            except Exception:
                continue
        return None

    def load(self) -> FrozenModelArtifacts:
        """Load frozen .keras model and verify expected specification without mutating anything."""
        if not self.model_path.exists():
            raise FileNotFoundError(f"Frozen model file not found: {self.model_path}")
        if not self.metadata_path.exists():
            raise FileNotFoundError(f"Frozen metadata file not found: {self.metadata_path}")

        with open(self.metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        threshold = float(metadata.get("threshold", FROZEN_ANOMALY_THRESHOLD))
        if abs(threshold - FROZEN_ANOMALY_THRESHOLD) > 1e-12:
            raise ValueError(
                f"Metadata threshold {threshold} does not match frozen threshold {FROZEN_ANOMALY_THRESHOLD}"
            )

        features = tuple(metadata.get("ai_features", FROZEN_FEATURES))
        if features != FROZEN_FEATURES:
            raise ValueError(f"Unexpected feature order in metadata: {features}")

        window_size = int(metadata.get("window_size", FROZEN_WINDOW_SIZE))
        if window_size != FROZEN_WINDOW_SIZE:
            raise ValueError(f"Unexpected window size in metadata: {window_size}")

        native = self._try_load_keras_native()
        if native is not None:
            model, runtime_backend = native
            input_shape = tuple(model.input_shape)
        else:
            model = _KerasArchiveNumpyRunner(self.model_path)
            runtime_backend = "keras_archive_numpy"
            input_shape = model.input_shape

        if input_shape != (None, FROZEN_WINDOW_SIZE, len(FROZEN_FEATURES)):
            raise ValueError(f"Unexpected model input shape: {input_shape}")

        self._artifacts = FrozenModelArtifacts(
            model=model,
            runtime_backend=runtime_backend,
            metadata=metadata,
            threshold=FROZEN_ANOMALY_THRESHOLD,
            window_size=FROZEN_WINDOW_SIZE,
            features=FROZEN_FEATURES,
        )
        return self._artifacts

    @property
    def is_loaded(self) -> bool:
        return self._artifacts is not None

    @property
    def runtime_backend(self) -> str:
        return self._artifacts.runtime_backend if self._artifacts else "unloaded"

    @property
    def threshold(self) -> float:
        return FROZEN_ANOMALY_THRESHOLD

    @property
    def metadata(self) -> Dict[str, Any]:
        return dict(self._artifacts.metadata) if self._artifacts else {}

    def predict_batch(self, scaled_windows: np.ndarray) -> List[Dict[str, Any]]:
        """Run actual model inference on a batch of scaled (N, 96, 3) windows."""
        if self._artifacts is None:
            raise RuntimeError("Frozen model is not loaded.")
        if scaled_windows.ndim != 3 or scaled_windows.shape[1:] != (FROZEN_WINDOW_SIZE, 3):
            raise ValueError(
                f"Expected scaled tensor shape (N, {FROZEN_WINDOW_SIZE}, 3), got {scaled_windows.shape}"
            )

        x = scaled_windows.astype(np.float32, copy=False)
        reconstructions = self._artifacts.model.predict(x, verbose=0)
        sq_diff = np.square(x - reconstructions)
        # Per-feature MSE across the 96 timesteps: shape (N, 3)
        per_feature_mse = np.mean(sq_diff, axis=1)
        # Overall MSE across (96, 3): equal to mean of per_feature_mse
        overall_mse = np.mean(per_feature_mse, axis=1)

        results: List[Dict[str, Any]] = []
        for idx in range(x.shape[0]):
            t_err = float(per_feature_mse[idx, 0])
            c_err = float(per_feature_mse[idx, 1])
            v_err = float(per_feature_mse[idx, 2])
            rec_err = float(overall_mse[idx])
            dom_idx = int(np.argmax(per_feature_mse[idx]))
            dom_sig = FROZEN_FEATURES[dom_idx]
            is_anom = bool(rec_err >= FROZEN_ANOMALY_THRESHOLD)
            ratio = rec_err / FROZEN_ANOMALY_THRESHOLD if FROZEN_ANOMALY_THRESHOLD > 0 else 0.0

            results.append(
                {
                    "temperature_error": t_err,
                    "current_error": c_err,
                    "voltage_error": v_err,
                    "reconstruction_error": rec_err,
                    "threshold": FROZEN_ANOMALY_THRESHOLD,
                    "threshold_ratio": ratio,
                    "is_anomaly": is_anom,
                    "dominant_signal": dom_sig,
                }
            )
        return results

    def predict_window(self, preprocessor: SequencePreprocessor) -> Dict[str, Any]:
        """Evaluate current preprocessor buffer; returns insufficient_history if < 96 valid steps."""
        valid_count = preprocessor.valid_count
        if not preprocessor.is_ready:
            return {
                "status": "insufficient_history",
                "model_ready": False,
                "valid_observation_count": valid_count,
                "required_observations": FROZEN_WINDOW_SIZE,
                "message": f"Collecting valid history: {valid_count}/{FROZEN_WINDOW_SIZE}",
                "window_start": None,
                "window_end": None,
                "reconstruction_error": None,
                "threshold": FROZEN_ANOMALY_THRESHOLD,
                "is_anomaly": None,
                "dominant_signal": None,
                "temperature_error": None,
                "current_error": None,
                "voltage_error": None,
            }

        model_input = preprocessor.build_model_input()
        if model_input is None:
            return {
                "status": "insufficient_history",
                "model_ready": False,
                "valid_observation_count": valid_count,
                "required_observations": FROZEN_WINDOW_SIZE,
                "message": f"Collecting valid history: {valid_count}/{FROZEN_WINDOW_SIZE}",
            }

        pred = self.predict_batch(model_input)[0]
        w_start, w_end = preprocessor.get_window_bounds()
        steps = preprocessor.buffer_steps
        contains_extreme_voltage = any(s.voltage < FROZEN_EXTREME_VOLTAGE_V for s in steps)

        return {
            "status": "anomaly" if pred["is_anomaly"] else "normal",
            "model_ready": True,
            "valid_observation_count": FROZEN_WINDOW_SIZE,
            "required_observations": FROZEN_WINDOW_SIZE,
            "window_start": w_start.isoformat() if w_start else None,
            "window_end": w_end.isoformat() if w_end else None,
            "reconstruction_error": pred["reconstruction_error"],
            "threshold": pred["threshold"],
            "threshold_ratio": pred["threshold_ratio"],
            "is_anomaly": pred["is_anomaly"],
            "dominant_signal": pred["dominant_signal"],
            "temperature_error": pred["temperature_error"],
            "current_error": pred["current_error"],
            "voltage_error": pred["voltage_error"],
            "contains_extreme_voltage": contains_extreme_voltage,
            "temperature_deviation": steps[-1].temperature_deviation,
            "expected_temperature": steps[-1].expected_temperature,
            "seasonal_baseline_supported": steps[-1].seasonal_baseline_supported,
        }


_shared_model_service: Optional[FrozenLSTMModelService] = None


def get_frozen_model_service() -> FrozenLSTMModelService:
    """Return process-wide singleton of FrozenLSTMModelService."""
    global _shared_model_service
    if _shared_model_service is None:
        _shared_model_service = FrozenLSTMModelService()
    return _shared_model_service
