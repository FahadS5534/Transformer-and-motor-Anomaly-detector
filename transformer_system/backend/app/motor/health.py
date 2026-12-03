from __future__ import annotations

_DISCLAIMER = (
    "Diagnostic software health indicator derived from R1–R7 rule deductions; "
    "not a certified electrical safety rating or failure probability."
)


def health_band(score: float) -> str:
    if score >= 85:
        return "Healthy"
    if score >= 70:
        return "Good"
    if score >= 50:
        return "Degraded"
    if score >= 25:
        return "Poor"
    return "Critical"


def calculate_health(rule_results: list[dict], cfg, protective_trip: bool = False) -> dict:
    if protective_trip:
        return {
            "score": 0.0,
            "band": "Critical",
            "status": "PROTECTIVE_TRIP",
            "provisional": False,
            "highest_active_severity": "Critical",
            "breakdown": {},
            "explanation": "Protective trip latched; software health score overridden to 0.0 (Critical) until operator acknowledgement and safe reset.",
            "disclaimer": _DISCLAIMER,
        }

    weights = cfg.health["weights"]
    factors = cfg.health["severity_factors"]
    levels = {item["rule_id"]: item.get("level") for item in rule_results}

    if len(rule_results) == 7 and all(levels.get(f"R{i}") == "Critical" for i in range(1, 8)):
        return {
            "score": 0.0,
            "band": "Critical",
            "status": "OK",
            "provisional": False,
            "highest_active_severity": "Critical",
            "breakdown": {
                f"R{i}": {
                    "weight": weights[f"R{i}"],
                    "level": "Critical",
                    "deduction": weights[f"R{i}"],
                }
                for i in range(1, 8)
            },
            "explanation": "All 7 rules (R1–R7) are at Critical severity.",
            "disclaimer": _DISCLAIMER,
        }

    r2_suppressed = (
        cfg.health.get("overlap", {}).get("R2_suppresses_R1_penalty", True)
        and levels.get("R2") in ("Warning", "Critical")
    )
    effective_r1_weight = 0.0 if r2_suppressed else weights["R1"]

    breakdown = {}
    score = 100.0
    deduction_parts = []
    for item in rule_results:
        rule_id = item["rule_id"]
        level = item.get("level")
        weight = effective_r1_weight if rule_id == "R1" else weights[rule_id]
        deduction = round(weight * factors.get(level or "Normal", 0.0), 4)
        breakdown[rule_id] = {
            "weight": weight,
            "level": level,
            "deduction": deduction,
            "suppressed_by_r2": bool(rule_id == "R1" and r2_suppressed),
        }
        score -= deduction
        if deduction > 0:
            deduction_parts.append(f"{rule_id} ({level}: -{deduction:.2f})")

    score = max(0.0, min(100.0, score))

    unavailable_rules = [
        item["rule_id"]
        for item in rule_results
        if item.get("status") in ("SKIPPED", "UNAVAILABLE")
    ]
    has_unavailable = len(unavailable_rules) > 0

    highest = None
    for level in ("Critical", "Warning"):
        if any(item.get("level") == level for item in rule_results):
            highest = level
            break

    if deduction_parts:
        explanation = f"Deductions from 100: {', '.join(deduction_parts)}."
    else:
        explanation = "No active rule deductions."
    if r2_suppressed and levels.get("R1") in ("Warning", "Critical"):
        explanation += " R1 penalty suppressed by active R2 overlap."
    if has_unavailable:
        explanation += f" Provisional: {', '.join(unavailable_rules)} skipped or unavailable."

    return {
        "score": round(score, 2),
        "band": health_band(score),
        "status": "PROVISIONAL" if has_unavailable else "OK",
        "provisional": has_unavailable,
        "highest_active_severity": highest,
        "breakdown": breakdown,
        "explanation": explanation,
        "disclaimer": _DISCLAIMER,
    }
