"""Scenario catalog, preview, validation, and custom simulation generation routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, HTTPException, Request

from ..scenario_generator import generate_custom_scenario, load_all_scenarios_catalog
from ..scenario_validator import validate_scenario_csv
from ..schemas import CustomSimulationRequest

router = APIRouter(prefix="/api/v1/scenarios", tags=["scenarios"])


@router.get("")
def list_scenarios(request: Request) -> Dict[str, Any]:
    catalog = load_all_scenarios_catalog()
    db = request.app.state.db
    for sc in catalog:
        db.upsert_scenario_meta(sc)
    return {
        "total": len(catalog),
        "prepared_count": sum(1 for s in catalog if s["source_type"] == "prepared"),
        "generated_count": sum(1 for s in catalog if s["source_type"] == "generated"),
        "scenarios": catalog,
    }


@router.get("/{case_id}")
def get_scenario_detail(request: Request, case_id: str) -> Dict[str, Any]:
    sc = request.app.state.scenario_lookup(case_id)
    if not sc:
        raise HTTPException(status_code=404, detail=f"Scenario '{case_id}' not found")
    csv_path = Path(sc["csv_path"])
    df = pd.read_csv(csv_path)
    validation = validate_scenario_csv(csv_path, verify_preprocessing=False)
    return {
        "scenario": sc,
        "validation": validation.to_dict(),
        "preview": df.to_dict(orient="records"),
    }


@router.post("/generate")
def create_custom_simulation(request: Request, payload: CustomSimulationRequest) -> Dict[str, Any]:
    meta = generate_custom_scenario(
        starting_ambient=payload.starting_ambient,
        starting_current=payload.starting_current,
        starting_voltage=payload.starting_voltage,
        profile=payload.profile,
        duration_hours=payload.duration_hours,
        name=payload.name,
        start_timestamp=payload.start_timestamp,
        ambient_delta=payload.ambient_delta,
        current_delta=payload.current_delta,
        voltage_delta=payload.voltage_delta,
        seed=payload.seed,
    )
    request.app.state.db.upsert_scenario_meta(meta)
    df = pd.read_csv(meta["csv_path"])
    return {
        "scenario": meta,
        "observations": df.to_dict(orient="records"),
    }
