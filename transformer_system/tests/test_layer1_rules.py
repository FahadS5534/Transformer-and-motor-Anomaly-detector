"""Tests for Layer 1 independent rule-based detection."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Layer1Config  # noqa: E402
from app.layer1_rules import Layer1RuleDetector  # noqa: E402


def test_all_six_rules_can_trigger():
    det = Layer1RuleDetector(config=Layer1Config(), case_id="T_RULES")
    t0 = datetime(2020, 1, 1, 0, 0)

    # Ambient warning + critical, current overload + critical, high voltage (2 steps persistence)
    for i in range(2):
        res = det.process_observation(t0 + timedelta(minutes=15 * i), 42.0, 180.0, 258.0)
    active_names = {r["rule"] for r in res["active_rules"]}
    assert {
        "ambient_warning",
        "ambient_critical",
        "current_overload",
        "current_critical",
        "voltage_high",
    }.issubset(active_names)

    # Now drop voltage to trigger voltage_low
    for i in range(2, 4):
        res = det.process_observation(t0 + timedelta(minutes=15 * i), 25.0, 70.0, 215.0)
    assert any(r["rule"] == "voltage_low" for r in res["active_rules"])


def test_hysteresis_persistence_and_recovery():
    cfg = Layer1Config()
    cfg.ambient_warning.persistence_steps = 2
    cfg.ambient_warning.min_hold_steps = 2
    cfg.ambient_warning.recovery_steps = 2
    cfg.ambient_warning.on_threshold = 36.0
    cfg.ambient_warning.off_threshold = 34.0

    det = Layer1RuleDetector(config=cfg, case_id="T_HYST")
    t0 = datetime(2020, 1, 1, 0, 0)

    # Single spike -> should NOT confirm yet (persistence=2)
    r1 = det.process_observation(t0, 37.0, 70.0, 240.0)
    assert not r1["has_active_rule"]
    # Drop -> pending resets
    r2 = det.process_observation(t0 + timedelta(minutes=15), 35.0, 70.0, 240.0)
    assert not r2["has_active_rule"]

    # Two consecutive hits >= 36 -> confirms at t+45m
    det.process_observation(t0 + timedelta(minutes=30), 36.5, 70.0, 240.0)
    r4 = det.process_observation(t0 + timedelta(minutes=45), 36.8, 70.0, 240.0)
    assert len(r4["newly_confirmed"]) == 1
    assert r4["has_active_rule"]

    # Enter hysteresis band (35.0 is between 34.0 and 36.0) -> MUST stay open!
    r5 = det.process_observation(t0 + timedelta(minutes=60), 35.0, 70.0, 240.0)
    assert r5["has_active_rule"]

    # Drop <= 34.0 for 2 steps -> recovers!
    r6 = det.process_observation(t0 + timedelta(minutes=75), 33.5, 70.0, 240.0)
    assert r6["has_active_rule"]  # recovery_steps=2: step 1 of 2
    r7 = det.process_observation(t0 + timedelta(minutes=90), 33.0, 70.0, 240.0)
    assert not r7["has_active_rule"]
    assert len(r7["newly_recovered"]) == 1

    ev = det.events[0]
    assert ev.open is False
    assert ev.end == t0 + timedelta(minutes=90)
    assert ev.duration_minutes == 60.0  # first_hit (30m) to end (90m)


def test_timestamp_gap_closes_open_event_and_resets_counters():
    det = Layer1RuleDetector(config=Layer1Config(), case_id="T_GAP")
    t0 = datetime(2020, 1, 1, 0, 0)
    det.process_observation(t0, 38.0, 70.0, 240.0)
    det.process_observation(t0 + timedelta(minutes=15), 38.0, 70.0, 240.0)
    assert det.events[0].open is True

    # 60-min jump -> gap closes previous event at t0+15m
    r_gap = det.process_observation(t0 + timedelta(minutes=75), 38.0, 70.0, 240.0)
    assert r_gap["gap_reset"] is True
    assert det.events[0].open is False
    assert det.events[0].end == t0 + timedelta(minutes=15)
    assert not r_gap["has_active_rule"]  # persistence restarted at 1/2
