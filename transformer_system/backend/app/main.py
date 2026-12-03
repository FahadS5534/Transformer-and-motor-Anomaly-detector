"""FastAPI application entrypoint for Transformer Monitoring and Predictive Maintenance."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import routes_monitoring, routes_replay, routes_reports, routes_scenarios
from .config import REPORTS_DIR, load_system_config
from .database import DatabaseManager
from .model_service import get_frozen_model_service
from .replay_engine import ReplayManager
from .reporting import export_prepared_scenarios_reports
from .scenario_generator import ensure_prepared_scenarios, load_all_scenarios_catalog


def create_app(generate_reports_on_startup: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = DatabaseManager()
        cfg = load_system_config()
        model_svc = get_frozen_model_service()
        manifest = ensure_prepared_scenarios(force_regenerate=False)
        for sc in load_all_scenarios_catalog():
            db.upsert_scenario_meta(sc)

        if generate_reports_on_startup and not (REPORTS_DIR / "layer3_summary.csv").exists():
            export_prepared_scenarios_reports(manifest, cfg, model_svc)

        def scenario_lookup(case_id: str) -> Optional[Dict[str, Any]]:
            for sc in load_all_scenarios_catalog():
                if sc["case_id"] == case_id:
                    return sc
            return None

        app.state.db = db
        app.state.system_config = cfg
        app.state.model_service = model_svc
        app.state.scenario_catalog = load_all_scenarios_catalog
        app.state.scenario_lookup = scenario_lookup
        app.state.replay_manager = ReplayManager(
            db=db,
            config_provider=lambda: app.state.system_config,
            scenario_lookup=scenario_lookup,
            model_service=model_svc,
        )
        yield
        await app.state.replay_manager.stop()

    app = FastAPI(
        title="Transformer Monitoring & Predictive Maintenance API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(routes_monitoring.router)
    app.include_router(routes_scenarios.router)
    app.include_router(routes_replay.router)
    app.include_router(routes_reports.router)

    return app


app = create_app()
