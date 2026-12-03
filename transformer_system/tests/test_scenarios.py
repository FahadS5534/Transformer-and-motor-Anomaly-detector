"""Tests for all 20 prepared scenarios and custom simulation generator."""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.scenario_generator import ensure_prepared_scenarios, generate_custom_scenario  # noqa: E402
from app.scenario_validator import validate_scenario_csv  # noqa: E402


def test_all_20_prepared_scenarios_valid():
    manifest = ensure_prepared_scenarios(force_regenerate=False)
    assert len(manifest) == 20
    case_ids = [m["case_id"] for m in manifest]
    assert case_ids == [f"CASE_{i:02d}" for i in range(1, 21)]

    for item in manifest:
        csv_path = Path(item["csv_path"])
        assert csv_path.exists()
        report = validate_scenario_csv(csv_path, verify_preprocessing=True)
        assert report.valid, f"{item['case_id']} failed: {report.errors}"
        assert report.row_count >= 96
        assert report.valid_window_count >= 1


def test_custom_simulation_generator_and_cleanup():
    meta = generate_custom_scenario(
        starting_ambient=29.0,
        starting_current=90.0,
        starting_voltage=238.0,
        profile="custom_variation",
        duration_hours=30,
        name="Pytest Custom Check",
        ambient_delta=10.0,
        current_delta=50.0,
        voltage_delta=-20.0,
        seed=123,
    )
    csv_path = Path(meta["csv_path"])
    meta_path = csv_path.parent / f"{meta['case_id'].lower()}_meta.json"
    try:
        assert meta["data_label"] == "SIMULATED"
        assert meta["observation_count"] == 120
        report = validate_scenario_csv(csv_path, verify_preprocessing=True)
        assert report.valid, report.errors
        assert report.valid_window_count == 25
    finally:
        if csv_path.exists():
            os.remove(csv_path)
        if meta_path.exists():
            os.remove(meta_path)
