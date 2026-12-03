"""Monitoring, detection layers, session history, and configuration API routes."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query, Request

from ..config import (
    FROZEN_ANOMALY_THRESHOLD,
    FROZEN_FEATURES,
    FROZEN_INTERVAL_MINUTES,
    FROZEN_WINDOW_SIZE,
    SystemConfig,
    save_system_config,
)
from ..layer1_rules import RULE_METADATA
from ..schemas import SystemConfigUpdateRequest

router = APIRouter(prefix="/api/v1", tags=["monitoring"])


@router.get("/health")
def health_check(request: Request) -> Dict[str, Any]:
    model_svc = request.app.state.model_service
    replay_mgr = request.app.state.replay_manager
    return {
        "status": "ok",
        "model_loaded": model_svc.is_loaded,
        "model_runtime_backend": model_svc.runtime_backend,
        "frozen_model": {
            "architecture": "LSTM Autoencoder",
            "window_size": FROZEN_WINDOW_SIZE,
            "interval_minutes": FROZEN_INTERVAL_MINUTES,
            "features": list(FROZEN_FEATURES),
            "threshold": FROZEN_ANOMALY_THRESHOLD,
            "read_only": True,
        },
        "replay_status": replay_mgr.get_state(include_history=False)["status"],
    }


@router.get("/overview")
def get_overview(request: Request) -> Dict[str, Any]:
    db = request.app.state.db
    replay_mgr = request.app.state.replay_manager
    scenarios = request.app.state.scenario_catalog()
    metrics = db.get_overview_metrics()
    sessions = db.list_sessions(limit=20)
    replay_state = replay_mgr.get_state(include_history=False)

    return {
        "metrics": metrics,
        "prepared_scenarios_count": sum(1 for s in scenarios if s["source_type"] == "prepared"),
        "generated_scenarios_count": sum(1 for s in scenarios if s["source_type"] == "generated"),
        "total_scenarios_count": len(scenarios),
        "recent_sessions": sessions,
        "active_replay": replay_state,
        "scenarios": scenarios,
    }


@router.get("/monitoring/live")
def get_live_monitoring(request: Request) -> Dict[str, Any]:
    replay_mgr = request.app.state.replay_manager
    state = replay_mgr.get_state(include_history=True)
    return {
        "replay": state,
        "frozen_threshold": FROZEN_ANOMALY_THRESHOLD,
        "required_observations": FROZEN_WINDOW_SIZE,
    }


@router.get("/layer1/rules")
def get_layer1_rules(
    request: Request,
    session_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    cfg: SystemConfig = request.app.state.system_config
    replay_state = request.app.state.replay_manager.get_state(include_history=False)
    db = request.app.state.db

    events = replay_state.get("layer1_events", [])
    active_rules = (
        replay_state["latest_layer1"].get("active_rules", [])
        if replay_state.get("latest_layer1")
        else []
    )
    if session_id:
        details = db.get_session_details(session_id)
        if not details:
            raise HTTPException(status_code=404, detail="Session not found")
        events = details["layer1_events"]
        active_rules = [e for e in events if e.get("open")]

    rules_cfg = {}
    for key, meta in RULE_METADATA.items():
        r_cfg = getattr(cfg.layer1, key)
        rules_cfg[key] = {**meta, **asdict(r_cfg)}

    return {
        "configured_rules": rules_cfg,
        "active_rules": active_rules,
        "events": events,
        "replay_status": replay_state["status"],
        "case_id": replay_state.get("case_id"),
    }


@router.get("/layer2/anomaly")
def get_layer2_anomaly(
    request: Request,
    session_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    model_svc = request.app.state.model_service
    replay_state = request.app.state.replay_manager.get_state(include_history=True)
    db = request.app.state.db

    scores = replay_state.get("layer2_scores", [])
    latest = replay_state.get("latest_layer2")
    if session_id:
        details = db.get_session_details(session_id)
        if not details:
            raise HTTPException(status_code=404, detail="Session not found")
        scores = details["layer2_scores"]
        latest = scores[-1] if scores else None

    return {
        "model_loaded": model_svc.is_loaded,
        "runtime_backend": model_svc.runtime_backend,
        "model_metadata": model_svc.metadata,
        "frozen_threshold": FROZEN_ANOMALY_THRESHOLD,
        "required_observations": FROZEN_WINDOW_SIZE,
        "valid_observations": replay_state.get("valid_observations", 0),
        "model_ready": replay_state.get("model_ready", False),
        "ai_readiness_message": replay_state.get("ai_readiness_message"),
        "latest": latest,
        "scores": scores,
    }


@router.get("/layer3/alerts")
def get_layer3_alerts(
    request: Request,
    source: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    session_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    cfg: SystemConfig = request.app.state.system_config
    replay_state = request.app.state.replay_manager.get_state(include_history=False)
    db = request.app.state.db

    if session_id:
        details = db.get_session_details(session_id)
        if not details:
            raise HTTPException(status_code=404, detail="Session not found")
        alerts = details["layer3_alerts"]
    else:
        alerts = replay_state.get("layer3_alerts", [])
        if not alerts:
            # Fallback to persisted recent alerts across completed sessions
            alerts = db.get_overview_metrics()["recent_layer3_alerts"]

    if source:
        alerts = [a for a in alerts if a["source"] == source]
    if severity:
        alerts = [a for a in alerts if a["severity"] == severity]

    return {
        "layer3_config": asdict(cfg.layer3),
        "active_alert": replay_state.get("latest_layer3", {}).get("active_alert")
        if replay_state.get("latest_layer3")
        else None,
        "alerts": alerts,
        "counts": {
            "total": len(alerts),
            "RULE_BASED": sum(1 for a in alerts if a["source"] == "RULE_BASED"),
            "AI_BASED": sum(1 for a in alerts if a["source"] == "AI_BASED"),
            "COMBINED": sum(1 for a in alerts if a["source"] == "COMBINED"),
        },
    }


@router.get("/sessions")
def list_sessions(request: Request, limit: int = Query(default=50, ge=1, le=200)) -> Dict[str, Any]:
    sessions = request.app.state.db.list_sessions(limit=limit)
    return {"sessions": sessions}


@router.get("/sessions/{session_id}")
def get_session_details(request: Request, session_id: str) -> Dict[str, Any]:
    details = request.app.state.db.get_session_details(session_id)
    if not details:
        raise HTTPException(status_code=404, detail="Session not found")
    return details


@router.get("/config")
def get_config(request: Request) -> Dict[str, Any]:
    cfg: SystemConfig = request.app.state.system_config
    return {
        "layer1": asdict(cfg.layer1),
        "layer3": asdict(cfg.layer3),
        "replay": asdict(cfg.replay),
        "frozen_model": {
            "architecture": "LSTM Autoencoder",
            "window_size": FROZEN_WINDOW_SIZE,
            "interval_minutes": FROZEN_INTERVAL_MINUTES,
            "features": list(FROZEN_FEATURES),
            "threshold": FROZEN_ANOMALY_THRESHOLD,
            "mutable": False,
            "note": "Frozen model weights, scaler, baseline, and AI threshold are read-only.",
        },
    }


@router.put("/config")
def update_config(request: Request, payload: SystemConfigUpdateRequest) -> Dict[str, Any]:
    cfg: SystemConfig = request.app.state.system_config

    if payload.layer1 is not None:
        for rule_name in RULE_METADATA:
            upd = getattr(payload.layer1, rule_name, None)
            if upd is not None:
                target = getattr(cfg.layer1, rule_name)
                for field_name, val in upd.model_dump(exclude_none=True).items():
                    setattr(target, field_name, val)
                if target.direction == "high" and target.off_threshold >= target.on_threshold:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Rule '{rule_name}' requires off_threshold < on_threshold for hysteresis.",
                    )
                if target.direction == "low" and target.off_threshold <= target.on_threshold:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Rule '{rule_name}' requires off_threshold > on_threshold for low hysteresis.",
                    )

    if payload.layer3 is not None:
        for field_name, val in payload.layer3.model_dump(exclude_none=True).items():
            setattr(cfg.layer3, field_name, val)
        if cfg.layer3.tau_off >= cfg.layer3.tau_on:
            raise HTTPException(
                status_code=422,
                detail="Layer 3 requires tau_off < tau_on for hysteresis.",
            )

    if payload.replay is not None:
        for field_name, val in payload.replay.model_dump(exclude_none=True).items():
            setattr(cfg.replay, field_name, val)

    save_system_config(cfg)
    return get_config(request)
