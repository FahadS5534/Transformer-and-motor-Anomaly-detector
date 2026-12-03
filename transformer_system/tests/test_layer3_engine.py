"""Tests for Layer 3 combined alert decision engine."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import FROZEN_ANOMALY_THRESHOLD, Layer3Config  # noqa: E402
from app.layer3_engine import Layer3CombinedEngine  # noqa: E402


def _l1(active_rules=None, severity="NORMAL"):
    return {
        "valid": True,
        "active_rules": active_rules or [],
        "highest_severity": severity,
    }


def _l2(ready=True, rec_err=0.08, dom="current"):
    return {
        "model_ready": ready,
        "reconstruction_error": rec_err if ready else None,
        "threshold": FROZEN_ANOMALY_THRESHOLD,
        "dominant_signal": dom if ready else None,
    }


def test_rule_only_ai_only_and_combined_sources():
    cfg = Layer3Config(n_enter=2, n_exit=2, min_hold_steps=2, merge_gap_steps=2)
    eng = Layer3CombinedEngine(config=cfg, case_id="T_L3")
    t0 = datetime(2020, 1, 1, 0, 0)

    # 1. Rule-only while AI reports normal
    for i in range(3):
        eng.process_step(
            t0 + timedelta(minutes=15 * i),
            _l1([{"rule": "ambient_warning"}], "WARNING"),
            _l2(ready=True, rec_err=0.09),
        )
    assert len(eng.events) == 1
    assert eng.events[0].source == "RULE_BASED"

    # Recover for 2 steps
    for i in range(3, 6):
        eng.process_step(t0 + timedelta(minutes=15 * i), _l1(), _l2(ready=True, rec_err=0.09))
    assert eng.events[0].open is False

    # Step 6-8: skip beyond merge_gap_steps=2, then AI-only
    for i in range(6, 9):
        eng.process_step(t0 + timedelta(minutes=15 * i), _l1(), _l2(ready=True, rec_err=0.09))
    for i in range(9, 12):
        eng.process_step(
            t0 + timedelta(minutes=15 * i),
            _l1(),
            _l2(ready=True, rec_err=0.35, dom="temperature_deviation"),
        )
    assert len(eng.events) == 2
    assert eng.events[1].source == "AI_BASED"

    # Now rule activates while AI event is open -> upgrades to COMBINED!
    eng.process_step(
        t0 + timedelta(minutes=15 * 12),
        _l1([{"rule": "current_overload"}], "WARNING"),
        _l2(ready=True, rec_err=0.35, dom="temperature_deviation"),
    )
    assert eng.events[1].source == "COMBINED"


def test_event_merging_and_gap_reset():
    cfg = Layer3Config(n_enter=1, n_exit=1, min_hold_steps=1, merge_gap_steps=2)
    eng = Layer3CombinedEngine(config=cfg, case_id="T_MERGE")
    t0 = datetime(2020, 1, 1, 0, 0)

    # Open at t0, hold 1, close at t+15m
    eng.process_step(t0, _l1([{"rule": "voltage_low"}], "HIGH"), _l2(ready=False))
    eng.process_step(t0 + timedelta(minutes=15), _l1(), _l2(ready=False))
    assert len(eng.events) == 1
    assert eng.events[0].open is False

    # Re-trigger within merge_gap_steps=2 at t+30m -> merges into same event!
    eng.process_step(t0 + timedelta(minutes=30), _l1([{"rule": "voltage_low"}], "HIGH"), _l2(ready=False))
    assert len(eng.events) == 1
    assert eng.events[0].open is True

    # Gap jump of 60m -> closes event and resets state
    res = eng.process_step(t0 + timedelta(minutes=90), _l1(), _l2(ready=False))
    assert res["gap_reset"] is True
    assert eng.events[0].open is False
