"""Prepared (20 cases) and Custom Scenario time-series generators."""

from __future__ import annotations

import json
import math
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from .config import (
    FROZEN_INTERVAL_MINUTES,
    FROZEN_WINDOW_SIZE,
    GENERATED_SCENARIOS_DIR,
    HISTORICAL_DATASET_PATH,
    PREPARED_SCENARIOS_DIR,
)
from .scenario_validator import VALUE_BOUNDS, validate_scenario_csv


BASE_HISTORICAL_START = "2019-10-24 15:45:00"
BASE_HISTORICAL_COUNT = 192  # 48 hours = 192 * 15-min steps (97 valid 96-step windows)


def _clamp(val: float, col: str) -> float:
    lo, hi = VALUE_BOUNDS[col]
    return float(min(hi, max(lo, val)))


def _smooth_window(n: int, start: int, peak_start: int, peak_end: int, end: int) -> np.ndarray:
    """Piecewise smooth cosine ramp-up, plateau, and cosine ramp-down in [0, 1]."""
    w = np.zeros(n, dtype=np.float64)
    for i in range(n):
        if i < start or i >= end:
            w[i] = 0.0
        elif i < peak_start:
            frac = (i - start) / max(1, peak_start - start)
            w[i] = 0.5 * (1.0 - math.cos(math.pi * frac))
        elif i <= peak_end:
            w[i] = 1.0
        else:
            frac = (i - peak_end) / max(1, end - peak_end)
            w[i] = 0.5 * (1.0 + math.cos(math.pi * frac))
    return w


def _load_base_historical_segment() -> pd.DataFrame:
    """Extract the verified 192-step contiguous normal historical base window."""
    df = pd.read_csv(HISTORICAL_DATASET_PATH)
    cols = list(df.columns)
    cols[0] = "timestamp"
    df.columns = cols
    df["ts"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["ambient"] = pd.to_numeric(df["temperature"], errors="coerce")
    df["current"] = pd.to_numeric(df["current"], errors="coerce")
    df["voltage"] = pd.to_numeric(df["voltage"], errors="coerce")
    df = df.dropna(subset=["ts", "ambient", "current", "voltage"]).sort_values("ts").reset_index(drop=True)

    start_dt = pd.Timestamp(BASE_HISTORICAL_START)
    sub = df[df["ts"] >= start_dt].iloc[:BASE_HISTORICAL_COUNT].copy()
    if len(sub) != BASE_HISTORICAL_COUNT:
        raise RuntimeError(f"Expected {BASE_HISTORICAL_COUNT} base historical rows, got {len(sub)}")
    # Ensure exact 15-min contiguity
    diffs = sub["ts"].diff().dropna().dt.total_seconds()
    if not (diffs == 900).all():
        raise RuntimeError("Base historical slice contains timestamp gaps.")

    return pd.DataFrame(
        {
            "timestamp": sub["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").values,
            "ambient": sub["ambient"].astype(float).round(3).values,
            "current": sub["current"].astype(float).round(3).values,
            "voltage": sub["voltage"].astype(float).round(3).values,
        }
    )


@dataclass
class PreparedScenarioSpec:
    case_id: str
    filename: str
    name: str
    category: str
    data_origin: str  # "historical" | "modified_historical" | "synthetic"
    parameters_modified: List[str]
    modification_method: str
    expected_purpose: str
    modifier: Callable[[pd.DataFrame], pd.DataFrame]


def _build_prepared_specs() -> List[PreparedScenarioSpec]:
    n = BASE_HISTORICAL_COUNT

    def mod_01(df: pd.DataFrame) -> pd.DataFrame:
        return df.copy()

    def mod_02(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 68, 108, 148, 184)
        out["ambient"] = [_clamp(a + 5.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        return out

    def mod_03(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 76, 152, 182)
        out["ambient"] = [_clamp(a + 11.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        return out

    def mod_04(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 84, 92, 126, 166)
        out["ambient"] = [_clamp(a + 16.0 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        return out

    def mod_05(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 50, 70, 170, 190)
        out["ambient"] = [_clamp(a + 17.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        return out

    def mod_06(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 64, 92, 144, 178)
        out["current"] = [_clamp(c + 30.0 * wi, "current") for c, wi in zip(out["current"], w)]
        return out

    def mod_07(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 76, 150, 180)
        out["current"] = [_clamp(c + 78.0 * wi, "current") for c, wi in zip(out["current"], w)]
        return out

    def mod_08(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        spikes = np.zeros(n, dtype=np.float64)
        for center in (62, 92, 122, 152):
            spikes += 105.0 * _smooth_window(n, center - 8, center - 2, center + 3, center + 10)
        out["current"] = [_clamp(c + sp, "current") for c, sp in zip(out["current"], spikes)]
        return out

    def mod_09(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 60, 78, 148, 178)
        out["voltage"] = [_clamp(v - 32.0 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_10(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 60, 78, 148, 178)
        out["voltage"] = [_clamp(v + 17.5 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_11(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 76, 152, 182)
        out["ambient"] = [_clamp(a + 12.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        out["current"] = [_clamp(c + 75.0 * wi, "current") for c, wi in zip(out["current"], w)]
        return out

    def mod_12(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 76, 152, 182)
        out["ambient"] = [_clamp(a + 12.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        out["voltage"] = [_clamp(v - 32.0 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_13(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 76, 152, 182)
        out["ambient"] = [_clamp(a + 12.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        out["voltage"] = [_clamp(v + 17.5 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_14(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 76, 152, 182)
        out["current"] = [_clamp(c + 82.0 * wi, "current") for c, wi in zip(out["current"], w)]
        out["voltage"] = [_clamp(v - 34.0 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_15(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 52, 72, 158, 184)
        osc = np.array([math.sin((i - 52) * 0.45) for i in range(n)]) * 26.0 * w
        out["current"] = [_clamp(c + 72.0 * wi, "current") for c, wi in zip(out["current"], w)]
        out["voltage"] = [_clamp(v + dv, "voltage") for v, dv in zip(out["voltage"], osc)]
        return out

    def mod_16(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        wt = _smooth_window(n, 54, 96, 150, 184)
        wc = _smooth_window(n, 88, 96, 134, 158)
        out["ambient"] = [_clamp(a + 13.0 * wi, "ambient") for a, wi in zip(out["ambient"], wt)]
        out["current"] = [_clamp(c + 108.0 * wi, "current") for c, wi in zip(out["current"], wc)]
        return out

    def mod_17(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 80, 156, 184)
        out["ambient"] = [_clamp(a + 11.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        out["current"] = [_clamp(c + 70.0 * wi, "current") for c, wi in zip(out["current"], w)]
        out["voltage"] = [_clamp(v - 31.0 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_18(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 56, 80, 156, 184)
        out["ambient"] = [_clamp(a + 11.5 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        out["current"] = [_clamp(c + 70.0 * wi, "current") for c, wi in zip(out["current"], w)]
        out["voltage"] = [_clamp(v + 17.0 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    def mod_19(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        env = _smooth_window(n, 38, 54, 168, 188)
        t_wave = np.array([max(0.0, math.sin((i - 38) * 0.28)) for i in range(n)]) * 13.5 * env
        c_wave = np.array([max(0.0, math.cos((i - 38) * 0.35)) for i in range(n)]) * 85.0 * env
        v_wave = np.array([math.sin((i - 38) * 0.42) for i in range(n)]) * 27.0 * env
        out["ambient"] = [_clamp(a + dt, "ambient") for a, dt in zip(out["ambient"], t_wave)]
        out["current"] = [_clamp(c + dc, "current") for c, dc in zip(out["current"], c_wave)]
        out["voltage"] = [_clamp(v + dv, "voltage") for v, dv in zip(out["voltage"], v_wave)]
        return out

    def mod_20(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        w = _smooth_window(n, 48, 68, 164, 188)
        out["ambient"] = [_clamp(a + 18.0 * wi, "ambient") for a, wi in zip(out["ambient"], w)]
        out["current"] = [_clamp(c + 112.0 * wi, "current") for c, wi in zip(out["current"], w)]
        out["voltage"] = [_clamp(v - 38.0 * wi, "voltage") for v, wi in zip(out["voltage"], w)]
        return out

    return [
        PreparedScenarioSpec(
            "CASE_01", "case_01_normal.csv", "Normal transformer operation",
            "Group A: Normal & Temperature", "historical", ["none"],
            "Unmodified 48-hour contiguous historical segment (2019-10-24 15:45 to 2019-10-26 15:30).",
            "Baseline normal operation verification across Layer 1, Layer 2, and Layer 3.", mod_01,
        ),
        PreparedScenarioSpec(
            "CASE_02", "case_02_slight_temperature_rise.csv", "Slight gradual temperature rise",
            "Group A: Normal & Temperature", "modified_historical", ["ambient"],
            "Smooth cosine ramp up to +5.5 °C on ambient temperature over steps 68..184.",
            "Demonstrate mild thermal drift that may remain below critical thresholds.", mod_02,
        ),
        PreparedScenarioSpec(
            "CASE_03", "case_03_sustained_high_temperature.csv", "Sustained high temperature",
            "Group A: Normal & Temperature", "modified_historical", ["ambient"],
            "Sustained +11.5 °C ambient elevation plateau (steps 76..152) with recovery.",
            "Demonstrate ambient warning/critical rule persistence, recovery, and AI response.", mod_03,
        ),
        PreparedScenarioSpec(
            "CASE_04", "case_04_rapid_temperature_rise.csv", "Rapid temperature rise",
            "Group A: Normal & Temperature", "modified_historical", ["ambient"],
            "Rapid 2-hour ramp to +16.0 °C ambient excursion (steps 84..126) followed by cooling.",
            "Demonstrate rapid thermal transient detection and recovery.", mod_04,
        ),
        PreparedScenarioSpec(
            "CASE_05", "case_05_sustained_overheating.csv", "Sustained overheating",
            "Group A: Normal & Temperature", "modified_historical", ["ambient"],
            "Prolonged +17.5 °C severe ambient overheating across steps 50..190.",
            "Demonstrate sustained critical thermal alerts and temperature-dominant AI error.", mod_05,
        ),
        PreparedScenarioSpec(
            "CASE_06", "case_06_slight_current_increase.csv", "Slight current increase",
            "Group B: Current & Voltage", "modified_historical", ["current"],
            "Smooth +30 A load bump over steps 64..178.",
            "Demonstrate mild load variation without forced false alarms.", mod_06,
        ),
        PreparedScenarioSpec(
            "CASE_07", "case_07_sustained_high_current.csv", "Sustained high current",
            "Group B: Current & Voltage", "modified_historical", ["current"],
            "Sustained +78 A current plateau over steps 56..180.",
            "Demonstrate current overload/critical persistence, hold, and recovery.", mod_07,
        ),
        PreparedScenarioSpec(
            "CASE_08", "case_08_repeated_current_spikes.csv", "Repeated current spikes",
            "Group B: Current & Voltage", "modified_historical", ["current"],
            "Four multi-step current surges (+105 A peak) centered at steps 62, 92, 122, 152.",
            "Demonstrate Layer 1/Layer 3 hysteresis, merge gap, and spike tracking.", mod_08,
        ),
        PreparedScenarioSpec(
            "CASE_09", "case_09_low_voltage.csv", "Low voltage",
            "Group B: Current & Voltage", "modified_historical", ["voltage"],
            "Sustained -32 V undervoltage sag across steps 60..178.",
            "Demonstrate low-voltage rule detection and voltage-signal AI reconstruction error.", mod_09,
        ),
        PreparedScenarioSpec(
            "CASE_10", "case_10_high_voltage.csv", "High voltage",
            "Group B: Current & Voltage", "modified_historical", ["voltage"],
            "Sustained +17.5 V overvoltage swell across steps 60..178.",
            "Demonstrate high-voltage rule detection and AI sequence sensitivity.", mod_10,
        ),
        PreparedScenarioSpec(
            "CASE_11", "case_11_high_temp_high_current.csv", "High temperature + high current",
            "Group C: Combined Abnormalities", "modified_historical", ["ambient", "current"],
            "Simultaneous +12.5 °C ambient rise and +75 A current elevation (steps 56..182).",
            "Demonstrate multi-rule activation and combined Layer 3 alert escalation.", mod_11,
        ),
        PreparedScenarioSpec(
            "CASE_12", "case_12_high_temp_low_voltage.csv", "High temperature + low voltage",
            "Group C: Combined Abnormalities", "modified_historical", ["ambient", "voltage"],
            "Simultaneous +12.5 °C ambient rise and -32 V sag (steps 56..182).",
            "Demonstrate thermal + undervoltage combined monitoring.", mod_12,
        ),
        PreparedScenarioSpec(
            "CASE_13", "case_13_high_temp_high_voltage.csv", "High temperature + high voltage",
            "Group C: Combined Abnormalities", "modified_historical", ["ambient", "voltage"],
            "Simultaneous +12.5 °C ambient rise and +17.5 V swell (steps 56..182).",
            "Demonstrate thermal + overvoltage combined monitoring.", mod_13,
        ),
        PreparedScenarioSpec(
            "CASE_14", "case_14_high_current_low_voltage.csv", "High current + low voltage",
            "Group C: Combined Abnormalities", "modified_historical", ["current", "voltage"],
            "Simultaneous +82 A current overload and -34 V voltage sag (steps 56..182).",
            "Demonstrate electrical stress combination across Layer 1 and Layer 2.", mod_14,
        ),
        PreparedScenarioSpec(
            "CASE_15", "case_15_high_current_voltage_fluctuations.csv", "High current + voltage fluctuations",
            "Group C: Combined Abnormalities", "modified_historical", ["current", "voltage"],
            "Sustained +72 A load increase combined with ±26 V oscillatory voltage swings.",
            "Demonstrate unstable voltage + overload behavior under hysteresis.", mod_15,
        ),
        PreparedScenarioSpec(
            "CASE_16", "case_16_temp_rise_current_surge.csv", "Temperature rise + current surge",
            "Group D: Complex Scenarios", "modified_historical", ["ambient", "current"],
            "Gradual +13 °C thermal rise overlaid with sharp +108 A current surge.",
            "Demonstrate staged anomaly onset transitioning from single to combined alerts.", mod_16,
        ),
        PreparedScenarioSpec(
            "CASE_17", "case_17_temp_rise_current_low_voltage.csv", "Temperature rise + current increase + low voltage",
            "Group D: Complex Scenarios", "modified_historical", ["ambient", "current", "voltage"],
            "Coincident +11.5 °C thermal rise, +70 A load increase, and -31 V sag.",
            "Demonstrate three-feature stress pattern across all detection layers.", mod_17,
        ),
        PreparedScenarioSpec(
            "CASE_18", "case_18_temp_rise_current_high_voltage.csv", "Temperature rise + current increase + high voltage",
            "Group D: Complex Scenarios", "modified_historical", ["ambient", "current", "voltage"],
            "Coincident +11.5 °C thermal rise, +70 A load increase, and +17 V swell.",
            "Demonstrate three-feature high-voltage stress pattern.", mod_18,
        ),
        PreparedScenarioSpec(
            "CASE_19", "case_19_repeated_thermal_electrical_fluctuations.csv", "Repeated thermal and electrical fluctuations",
            "Group D: Complex Scenarios", "modified_historical", ["ambient", "current", "voltage"],
            "Multi-frequency thermal (+13.5 °C), current (+85 A), and voltage (±27 V) oscillations.",
            "Demonstrate repeated cycling, hysteresis stability, and event merging.", mod_19,
        ),
        PreparedScenarioSpec(
            "CASE_20", "case_20_severe_combined_condition.csv", "Severe combined abnormal operating condition",
            "Group D: Complex Scenarios", "modified_historical", ["ambient", "current", "voltage"],
            "Severe +18.0 °C overheating, +112 A critical current, and -38 V undervoltage.",
            "Demonstrate maximum-severity combined Layer 1 + Layer 2 + Layer 3 alert behavior.", mod_20,
        ),
    ]


def ensure_prepared_scenarios(force_regenerate: bool = False) -> List[Dict[str, Any]]:
    """Create, validate, and document all 20 prepared scenarios and manifest.json."""
    PREPARED_SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = PREPARED_SCENARIOS_DIR / "manifest.json"
    specs = _build_prepared_specs()

    if manifest_path.exists() and not force_regenerate:
        with open(manifest_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if len(existing) == 20:
            resolved = []
            all_ok = True
            for item in existing:
                local_csv = PREPARED_SCENARIOS_DIR / item["filename"]
                if not local_csv.exists():
                    all_ok = False
                    break
                item_copy = dict(item)
                item_copy["csv_path"] = str(local_csv)
                resolved.append(item_copy)
            if all_ok:
                return resolved

    base_df = _load_base_historical_segment()
    manifest: List[Dict[str, Any]] = []

    for spec in specs:
        out_df = spec.modifier(base_df)
        for col in ("ambient", "current", "voltage"):
            out_df[col] = out_df[col].round(3)

        csv_path = PREPARED_SCENARIOS_DIR / spec.filename
        out_df.to_csv(csv_path, index=False)

        validation = validate_scenario_csv(csv_path, verify_preprocessing=True)
        if not validation.valid:
            raise RuntimeError(
                f"Prepared scenario {spec.case_id} failed validation: {validation.errors}"
            )

        manifest.append(
            {
                "case_id": spec.case_id,
                "filename": spec.filename,
                "name": spec.name,
                "category": spec.category,
                "source_type": "prepared",
                "data_origin": spec.data_origin,
                "data_label": "SIMULATED" if spec.data_origin != "historical" else "HISTORICAL_REPLAY",
                "description": spec.modification_method,
                "parameters_modified": spec.parameters_modified,
                "modification_method": spec.modification_method,
                "expected_purpose": spec.expected_purpose,
                "observation_count": validation.row_count,
                "valid_windows": validation.valid_window_count,
                "start_timestamp": validation.start_timestamp,
                "end_timestamp": validation.end_timestamp,
                "stats": validation.stats,
                "csv_path": str(csv_path),
                "validated": True,
            }
        )

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    return manifest


def generate_custom_scenario(
    starting_ambient: float,
    starting_current: float,
    starting_voltage: float,
    profile: str,
    duration_hours: int,
    name: Optional[str] = None,
    start_timestamp: Optional[str] = None,
    ambient_delta: float = 0.0,
    current_delta: float = 0.0,
    voltage_delta: float = 0.0,
    seed: int = 42,
) -> Dict[str, Any]:
    """Generate a validated custom SIMULATED time series (>= 96 steps) stored separately."""
    GENERATED_SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)
    n_steps = max(FROZEN_WINDOW_SIZE, int((duration_hours * 60) / FROZEN_INTERVAL_MINUTES))

    if start_timestamp:
        base_ts = pd.to_datetime(start_timestamp).to_pydatetime().replace(tzinfo=None)
    else:
        base_ts = datetime(2020, 4, 15, 0, 0, 0)

    rng = np.random.default_rng(seed)
    idx = np.arange(n_steps, dtype=np.float64)
    # Diurnal cycle (96 steps = 24h) + smooth non-repeating variation
    diurnal_t = 2.8 * np.sin(2.0 * math.pi * (idx - 24.0) / 96.0)
    diurnal_c = 16.0 * np.sin(2.0 * math.pi * (idx - 32.0) / 96.0) + 5.0 * np.cos(2.0 * math.pi * idx / 48.0)
    diurnal_v = -2.5 * np.sin(2.0 * math.pi * (idx - 32.0) / 96.0)

    noise_t = rng.normal(0.0, 0.35, size=n_steps)
    noise_c = rng.normal(0.0, 2.2, size=n_steps)
    noise_v = rng.normal(0.0, 0.85, size=n_steps)

    # Profile perturbation envelope over middle section so initial history & recovery are visible
    s_start = min(36, n_steps // 4)
    p_start = min(s_start + 24, n_steps // 2)
    p_end = max(p_start + 16, int(n_steps * 0.78))
    s_end = max(p_end + 8, int(n_steps * 0.94))
    env = _smooth_window(n_steps, s_start, p_start, p_end, s_end)

    t_shift = np.zeros(n_steps)
    c_shift = np.zeros(n_steps)
    v_shift = np.zeros(n_steps)

    if profile == "normal":
        pass
    elif profile == "mild_temperature_rise":
        t_shift = 5.5 * env
    elif profile == "high_temperature":
        t_shift = 13.5 * env
    elif profile == "current_overload":
        c_shift = 80.0 * env
    elif profile == "voltage_abnormality":
        v_shift = -32.0 * env
    elif profile == "combined_abnormality":
        t_shift = 13.0 * env
        c_shift = 78.0 * env
        v_shift = -30.0 * env
    elif profile == "custom_variation":
        t_shift = ambient_delta * env
        c_shift = current_delta * env
        v_shift = voltage_delta * env
    else:
        raise ValueError(f"Unknown scenario profile: {profile}")

    timestamps = [
        (base_ts + timedelta(minutes=FROZEN_INTERVAL_MINUTES * i)).strftime("%Y-%m-%d %H:%M:%S")
        for i in range(n_steps)
    ]
    amb_vals = [
        round(_clamp(starting_ambient + diurnal_t[i] + t_shift[i] + noise_t[i], "ambient"), 3)
        for i in range(n_steps)
    ]
    cur_vals = [
        round(_clamp(starting_current + diurnal_c[i] + c_shift[i] + noise_c[i], "current"), 3)
        for i in range(n_steps)
    ]
    volt_vals = [
        round(_clamp(starting_voltage + diurnal_v[i] + v_shift[i] + noise_v[i], "voltage"), 3)
        for i in range(n_steps)
    ]

    case_id = f"GEN_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6].upper()}"
    filename = f"{case_id.lower()}_{profile}.csv"
    csv_path = GENERATED_SCENARIOS_DIR / filename

    df = pd.DataFrame(
        {
            "timestamp": timestamps,
            "ambient": amb_vals,
            "current": cur_vals,
            "voltage": volt_vals,
        }
    )
    df.to_csv(csv_path, index=False)

    validation = validate_scenario_csv(csv_path, verify_preprocessing=True)
    if not validation.valid:
        raise RuntimeError(f"Generated scenario failed validation: {validation.errors}")

    display_name = name.strip() if name and name.strip() else f"Custom {profile.replace('_', ' ').title()}"
    meta = {
        "case_id": case_id,
        "filename": filename,
        "name": display_name,
        "category": "Generated Simulation (SIMULATED)",
        "source_type": "generated",
        "data_origin": "synthetic",
        "data_label": "SIMULATED",
        "description": (
            f"SIMULATED {profile} profile ({duration_hours}h, start T={starting_ambient}°C, "
            f"I={starting_current}A, V={starting_voltage}V)."
        ),
        "parameters_modified": [profile],
        "generation_params": {
            "starting_ambient": starting_ambient,
            "starting_current": starting_current,
            "starting_voltage": starting_voltage,
            "profile": profile,
            "duration_hours": duration_hours,
            "ambient_delta": ambient_delta,
            "current_delta": current_delta,
            "voltage_delta": voltage_delta,
            "seed": seed,
        },
        "observation_count": validation.row_count,
        "valid_windows": validation.valid_window_count,
        "start_timestamp": validation.start_timestamp,
        "end_timestamp": validation.end_timestamp,
        "stats": validation.stats,
        "csv_path": str(csv_path),
        "validated": True,
    }

    meta_path = GENERATED_SCENARIOS_DIR / f"{case_id.lower()}_meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    return meta


def load_all_scenarios_catalog() -> List[Dict[str, Any]]:
    """Return all validated prepared (20) + generated custom scenarios."""
    catalog = list(ensure_prepared_scenarios(force_regenerate=False))
    if GENERATED_SCENARIOS_DIR.exists():
        for meta_file in sorted(GENERATED_SCENARIOS_DIR.glob("*_meta.json"), reverse=True):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    m = json.load(f)
                local_csv = GENERATED_SCENARIOS_DIR / m["filename"]
                if local_csv.exists():
                    m["csv_path"] = str(local_csv)
                    catalog.append(m)
            except Exception:
                continue
    return catalog
