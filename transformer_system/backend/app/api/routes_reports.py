"""Reports, scenario-wise evaluation, and downloadable CSV export endpoints."""

from __future__ import annotations

from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from ..config import REPORTS_DIR
from ..reporting import (
    export_prepared_scenarios_reports,
    load_frozen_model_metrics,
    rows_to_csv_string,
)
from ..scenario_generator import ensure_prepared_scenarios

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/evaluation")
def get_evaluation_reports(request: Request) -> Dict[str, Any]:
    cfg = request.app.state.system_config
    model_svc = request.app.state.model_service
    manifest = ensure_prepared_scenarios()

    summary_path = REPORTS_DIR / "layer3_summary.csv"
    if not summary_path.exists():
        export_prepared_scenarios_reports(manifest, cfg, model_svc)

    summary_df = pd.read_csv(summary_path) if summary_path.exists() else pd.DataFrame()
    l1_df = (
        pd.read_csv(REPORTS_DIR / "layer1_rule_events.csv")
        if (REPORTS_DIR / "layer1_rule_events.csv").exists()
        else pd.DataFrame()
    )
    l2_df = (
        pd.read_csv(REPORTS_DIR / "layer2_replay_scores.csv")
        if (REPORTS_DIR / "layer2_replay_scores.csv").exists()
        else pd.DataFrame()
    )
    cal_df = (
        pd.read_csv(REPORTS_DIR / "layer3_combined_cal.csv")
        if (REPORTS_DIR / "layer3_combined_cal.csv").exists()
        else pd.DataFrame()
    )
    test_df = (
        pd.read_csv(REPORTS_DIR / "layer3_combined_test.csv")
        if (REPORTS_DIR / "layer3_combined_test.csv").exists()
        else pd.DataFrame()
    )

    def clean_records(df: pd.DataFrame) -> list[dict[str, Any]]:
        if df.empty:
            return []
        return df.where(pd.notna(df), None).to_dict(orient="records")

    return {
        "frozen_model_metrics": load_frozen_model_metrics(),
        "scenario_summary": clean_records(
            summary_df[summary_df["scope"] == "PREPARED_SCENARIO"] if not summary_df.empty else summary_df
        ),
        "historical_split_summary": clean_records(
            summary_df[summary_df["scope"] != "PREPARED_SCENARIO"] if not summary_df.empty else summary_df
        ),
        "counts": {
            "layer1_rule_events": len(l1_df),
            "layer2_replay_scores": len(l2_df),
            "layer2_anomalies": int(l2_df["is_anomaly"].sum()) if not l2_df.empty else 0,
            "layer3_cal_alerts": len(cal_df),
            "layer3_test_alerts": len(test_df),
        },
        "layer1_events_preview": clean_records(l1_df.head(100)),
        "layer3_cal_alerts": clean_records(cal_df),
        "layer3_test_alerts": clean_records(test_df),
        "sessions": request.app.state.db.list_sessions(limit=25),
    }


@router.post("/regenerate")
def regenerate_reports(request: Request) -> Dict[str, Any]:
    cfg = request.app.state.system_config
    model_svc = request.app.state.model_service
    manifest = ensure_prepared_scenarios()
    res = export_prepared_scenarios_reports(manifest, cfg, model_svc)
    return {"status": "regenerated", "details": res}


@router.get("/download/{report_name}")
def download_report_csv(request: Request, report_name: str) -> Response:
    allowed = {
        "layer1_rule_events": REPORTS_DIR / "layer1_rule_events.csv",
        "layer2_replay_scores": REPORTS_DIR / "layer2_replay_scores.csv",
        "layer3_combined_cal": REPORTS_DIR / "layer3_combined_cal.csv",
        "layer3_combined_test": REPORTS_DIR / "layer3_combined_test.csv",
        "layer3_summary": REPORTS_DIR / "layer3_summary.csv",
    }
    if report_name not in allowed:
        raise HTTPException(status_code=404, detail=f"Unknown report '{report_name}'")

    target = allowed[report_name]
    if not target.exists():
        manifest = ensure_prepared_scenarios()
        export_prepared_scenarios_reports(
            manifest, request.app.state.system_config, request.app.state.model_service
        )

    content = target.read_text(encoding="utf-8")
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{report_name}.csv"'},
    )


@router.get("/session/{session_id}/download")
def download_session_csv(request: Request, session_id: str) -> Response:
    details = request.app.state.db.get_session_details(session_id)
    if not details:
        raise HTTPException(status_code=404, detail="Session not found")

    sess = details["session"]
    l3_csv = rows_to_csv_string(
        details["layer3_alerts"],
        [
            "case_id",
            "event_id",
            "source",
            "severity",
            "start_ts",
            "confirm_ts",
            "end_ts",
            "duration_minutes",
            "open",
            "rules_triggered",
            "max_reconstruction_error",
            "dominant_signal",
            "closed_reason",
        ],
    )
    l1_csv = rows_to_csv_string(
        details["layer1_events"],
        [
            "case_id",
            "rule",
            "severity",
            "first_hit",
            "confirm",
            "end_ts",
            "duration_minutes",
            "open",
            "peak_value",
            "closed_reason",
        ],
    )
    l2_csv = rows_to_csv_string(
        details["layer2_scores"],
        [
            "case_id",
            "window_start",
            "window_end",
            "reconstruction_error",
            "threshold",
            "is_anomaly",
            "dominant_signal",
        ],
    )
    combined = (
        f"# Session Report: {sess['session_id']} ({sess['case_id']} - {sess['scenario_name']})\n"
        f"# Data Label: {sess['data_label']}\n\n"
        f"[LAYER3_COMBINED_ALERTS]\n{l3_csv}\n"
        f"[LAYER1_RULE_EVENTS]\n{l1_csv}\n"
        f"[LAYER2_AI_SCORES]\n{l2_csv}\n"
    )
    return Response(
        content=combined,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{sess["case_id"]}_session_report.csv"'},
    )
