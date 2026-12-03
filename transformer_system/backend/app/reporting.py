"""Reporting, evaluation summary, and CSV export generation for Layers 1, 2, and 3."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from .config import (
    FROZEN_ANOMALY_THRESHOLD,
    FROZEN_METRICS_PATH,
    FROZEN_SPLIT_MANIFEST_PATH,
    HISTORICAL_DATASET_PATH,
    REPORTS_DIR,
    SystemConfig,
)
from .layer1_rules import Layer1RuleDetector
from .layer2_anomaly import Layer2AnomalyDetector
from .layer3_engine import Layer3CombinedEngine
from .model_service import FrozenLSTMModelService, get_frozen_model_service


def _load_historical_clean() -> pd.DataFrame:
    df = pd.read_csv(HISTORICAL_DATASET_PATH)
    cols = list(df.columns)
    cols[0] = "timestamp"
    df.columns = cols
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["temperature_num"] = pd.to_numeric(df["temperature"], errors="coerce")
    df["current_num"] = pd.to_numeric(df["current"], errors="coerce")
    df["voltage_num"] = pd.to_numeric(df["voltage"], errors="coerce")
    return df.sort_values("timestamp_dt").reset_index(drop=True)


def run_batch_case(
    case_id: str,
    df: pd.DataFrame,
    config: SystemConfig,
    model_service: Optional[FrozenLSTMModelService] = None,
    segment: str = "replay",
) -> Dict[str, Any]:
    """Run an entire DataFrame (timestamp, ambient, current, voltage) through L1->L2->L3."""
    svc = model_service or get_frozen_model_service()
    l1 = Layer1RuleDetector(config=config.layer1, case_id=case_id)
    l2 = Layer2AnomalyDetector(model_service=svc, case_id=case_id, segment=segment)
    l3 = Layer3CombinedEngine(config=config.layer3, case_id=case_id)

    for _, row in df.iterrows():
        ts = row["timestamp"]
        amb = row["ambient"]
        cur = row["current"]
        volt = row["voltage"]
        l1_out = l1.process_observation(ts, amb, cur, volt)
        l2_out = l2.process_observation(ts, amb, cur, volt)
        l3.process_step(ts, l1_out, l2_out)

    l1_events = l1.get_events_dicts()
    l2_scores = l2.get_scores_dicts()
    l3_alerts = l3.get_events_dicts()

    max_err = max((s["reconstruction_error"] for s in l2_scores), default=None)
    mean_err = (
        round(sum(s["reconstruction_error"] for s in l2_scores) / len(l2_scores), 6)
        if l2_scores
        else None
    )

    return {
        "case_id": case_id,
        "observation_count": len(df),
        "layer1_events": l1_events,
        "layer2_scores": l2_scores,
        "layer3_alerts": l3_alerts,
        "summary": {
            "case_id": case_id,
            "observations": len(df),
            "valid_windows": len(l2_scores),
            "layer1_rule_events": len(l1_events),
            "layer2_anomalies": sum(1 for s in l2_scores if s["is_anomaly"]),
            "threshold": FROZEN_ANOMALY_THRESHOLD,
            "max_reconstruction_error": round(max_err, 6) if max_err is not None else None,
            "mean_reconstruction_error": mean_err,
            "layer3_total_alerts": len(l3_alerts),
            "layer3_rule_only": sum(1 for a in l3_alerts if a["source"] == "RULE_BASED"),
            "layer3_ai_only": sum(1 for a in l3_alerts if a["source"] == "AI_BASED"),
            "layer3_combined": sum(1 for a in l3_alerts if a["source"] == "COMBINED"),
        },
    }


def generate_split_reports(
    config: SystemConfig,
    model_service: Optional[FrozenLSTMModelService] = None,
) -> Dict[str, Any]:
    """Run Layer 1/2/3 on historical VALIDATION (cal) and TEST splits and export Layer 3 CSVs."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    svc = model_service or get_frozen_model_service()
    df = _load_historical_clean()
    with open(FROZEN_SPLIT_MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    cal_alerts: List[Dict[str, Any]] = []
    test_alerts: List[Dict[str, Any]] = []
    split_summaries: List[Dict[str, Any]] = []

    for split_name, target_list in (("VALIDATION", cal_alerts), ("TEST", test_alerts)):
        for entry in manifest:
            if not entry.get("eligible") or entry.get("holdout_assignment") != split_name:
                continue
            month = entry["month"]
            start_key = "validation_start" if split_name == "VALIDATION" else "test_start"
            end_key = "validation_end" if split_name == "VALIDATION" else "test_end"
            sub = df[
                (df["timestamp_dt"] >= pd.Timestamp(entry[start_key]))
                & (df["timestamp_dt"] <= pd.Timestamp(entry[end_key]))
            ].copy()
            case_df = pd.DataFrame(
                {
                    "timestamp": sub["timestamp_dt"].dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "ambient": sub["temperature_num"],
                    "current": sub["current_num"],
                    "voltage": sub["voltage_num"],
                }
            )
            res = run_batch_case(
                case_id=f"HIST_{split_name}_M{month:02d}",
                df=case_df,
                config=config,
                model_service=svc,
                segment=f"{split_name}_M{month:02d}",
            )
            for a in res["layer3_alerts"]:
                row = dict(a)
                row["split"] = split_name
                row["month"] = month
                row["rules_triggered"] = ";".join(a.get("rules_triggered", []))
                target_list.append(row)
            s_row = dict(res["summary"])
            s_row["split"] = split_name
            s_row["month"] = month
            split_summaries.append(s_row)

    cal_cols = [
        "case_id",
        "split",
        "month",
        "event_id",
        "source",
        "severity",
        "start",
        "confirm",
        "end",
        "duration_minutes",
        "open",
        "rules_triggered",
        "max_reconstruction_error",
        "dominant_signal",
        "closed_reason",
    ]
    pd.DataFrame(cal_alerts, columns=cal_cols).to_csv(
        REPORTS_DIR / "layer3_combined_cal.csv", index=False
    )
    pd.DataFrame(test_alerts, columns=cal_cols).to_csv(
        REPORTS_DIR / "layer3_combined_test.csv", index=False
    )
    return {
        "cal_alerts_count": len(cal_alerts),
        "test_alerts_count": len(test_alerts),
        "split_summaries": split_summaries,
    }


def export_prepared_scenarios_reports(
    scenarios_manifest: List[Dict[str, Any]],
    config: SystemConfig,
    model_service: Optional[FrozenLSTMModelService] = None,
) -> Dict[str, Any]:
    """Run all 20 prepared scenarios through L1->L2->L3 and write required report CSVs."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    svc = model_service or get_frozen_model_service()

    all_l1_events: List[Dict[str, Any]] = []
    all_l2_scores: List[Dict[str, Any]] = []
    scenario_summaries: List[Dict[str, Any]] = []

    for sc in scenarios_manifest:
        case_id = sc["case_id"]
        df = pd.read_csv(sc["csv_path"])
        res = run_batch_case(
            case_id=case_id,
            df=df,
            config=config,
            model_service=svc,
            segment=sc.get("category", "prepared"),
        )
        all_l1_events.extend(res["layer1_events"])
        all_l2_scores.extend(res["layer2_scores"])
        summary_row = dict(res["summary"])
        summary_row["scenario_name"] = sc["name"]
        summary_row["category"] = sc.get("category", "")
        summary_row["data_origin"] = sc.get("data_origin", "")
        scenario_summaries.append(summary_row)

    l1_cols = [
        "case_id",
        "rule",
        "severity",
        "first_hit",
        "confirm",
        "end",
        "duration_minutes",
        "open",
        "peak_value",
        "closed_reason",
    ]
    pd.DataFrame(all_l1_events, columns=l1_cols).to_csv(
        REPORTS_DIR / "layer1_rule_events.csv", index=False
    )

    l2_cols = [
        "case_id",
        "window_start",
        "window_end",
        "segment",
        "reconstruction_error",
        "threshold",
        "is_anomaly",
        "dominant_signal",
        "temperature_error",
        "current_error",
        "voltage_error",
    ]
    pd.DataFrame(all_l2_scores, columns=l2_cols).to_csv(
        REPORTS_DIR / "layer2_replay_scores.csv", index=False
    )

    split_res = generate_split_reports(config=config, model_service=svc)

    # Combine split + scenario summaries into layer3_summary.csv
    summary_rows: List[Dict[str, Any]] = []
    for sr in split_res["split_summaries"]:
        summary_rows.append(
            {
                "scope": f"HISTORICAL_{sr['split']}",
                "case_id": sr["case_id"],
                "scenario_name": f"Historical {sr['split']} Month {sr['month']}",
                "observations": sr["observations"],
                "valid_windows": sr["valid_windows"],
                "layer1_rule_events": sr["layer1_rule_events"],
                "layer2_anomalies": sr["layer2_anomalies"],
                "max_reconstruction_error": sr["max_reconstruction_error"],
                "mean_reconstruction_error": sr["mean_reconstruction_error"],
                "layer3_total_alerts": sr["layer3_total_alerts"],
                "layer3_rule_only": sr["layer3_rule_only"],
                "layer3_ai_only": sr["layer3_ai_only"],
                "layer3_combined": sr["layer3_combined"],
            }
        )
    for sc_s in scenario_summaries:
        summary_rows.append(
            {
                "scope": "PREPARED_SCENARIO",
                "case_id": sc_s["case_id"],
                "scenario_name": sc_s["scenario_name"],
                "observations": sc_s["observations"],
                "valid_windows": sc_s["valid_windows"],
                "layer1_rule_events": sc_s["layer1_rule_events"],
                "layer2_anomalies": sc_s["layer2_anomalies"],
                "max_reconstruction_error": sc_s["max_reconstruction_error"],
                "mean_reconstruction_error": sc_s["mean_reconstruction_error"],
                "layer3_total_alerts": sc_s["layer3_total_alerts"],
                "layer3_rule_only": sc_s["layer3_rule_only"],
                "layer3_ai_only": sc_s["layer3_ai_only"],
                "layer3_combined": sc_s["layer3_combined"],
            }
        )

    pd.DataFrame(summary_rows).to_csv(REPORTS_DIR / "layer3_summary.csv", index=False)

    return {
        "layer1_events_total": len(all_l1_events),
        "layer2_scores_total": len(all_l2_scores),
        "scenario_summaries": scenario_summaries,
        "split_results": split_res,
    }


def load_frozen_model_metrics() -> Dict[str, Any]:
    if FROZEN_METRICS_PATH.exists():
        with open(FROZEN_METRICS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def rows_to_csv_string(rows: List[Dict[str, Any]], fieldnames: Optional[List[str]] = None) -> str:
    if not rows and not fieldnames:
        return ""
    cols = fieldnames or list(rows[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        flat = dict(row)
        for k, v in flat.items():
            if isinstance(v, list):
                flat[k] = ";".join(str(x) for x in v)
        writer.writerow(flat)
    return buf.getvalue()
