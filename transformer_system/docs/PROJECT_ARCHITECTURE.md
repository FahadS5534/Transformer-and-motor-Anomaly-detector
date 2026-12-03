# Project Architecture — Transformer Monitoring & Predictive Maintenance System

## 1. Directory Structure

```text
transformer_system/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app factory, lifespan, CORS, router registration
│   │   ├── config.py                  # Paths, frozen model constants, mutable operational settings
│   │   ├── database.py                # SQLite schema initialization & repository helpers
│   │   ├── schemas.py                 # Pydantic request/response contracts
│   │   ├── preprocessing.py           # Exact monthly baseline lookup, gap detection, (96,3) windowing & scaling
│   │   ├── model_service.py           # Frozen Keras LSTM Autoencoder loader, verifier, and inference
│   │   ├── layer1_rules.py            # Independent Rule-Based Detection (hysteresis, persistence, hold, recovery)
│   │   ├── layer2_anomaly.py          # Layer 2 wrapper around frozen LSTM Autoencoder
│   │   ├── layer3_engine.py           # Combined Alert Decision Engine (tau_on/off, n_enter/exit, merge, source)
│   │   ├── scenario_validator.py      # CSV schema, ordering, 15-min interval, range & duplicate checks
│   │   ├── scenario_generator.py      # 20 prepared scenarios builder + custom simulation generator
│   │   ├── replay_engine.py           # Chronological replay orchestrator, speed control, WebSocket broadcaster
│   │   ├── reporting.py               # CSV report builders, Layer 1/2/3 batch pipeline runner & exports
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── routes_scenarios.py    # Prepared & generated scenario endpoints + custom generation
│   │       ├── routes_replay.py       # Start, pause, resume, stop, reset, speed, WS /ws/replay
│   │       ├── routes_monitoring.py   # Overview, live status, Layer 1/2/3 queries, config endpoints
│   │       └── routes_reports.py      # Evaluation summaries, CSV downloads, report exports
│   └── requirements.txt
├── frontend/                          # Independent React + TypeScript + Vite + Tailwind CSS app
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── types/                     # Strict TypeScript interfaces matching backend schemas
│       ├── services/                  # Typed REST client & WebSocket client
│       ├── components/                # Layout, sidebar, charts, status badges, timelines
│       └── pages/                     # 9 engineering pages (Overview, Monitoring, Lab, Custom Sim,
│                                      # AI Anomaly, Rules, Combined Alerts, Reports, Configuration)
├── simulation_data/
│   ├── prepared_scenarios/            # 20 validated CSV files + manifest.json
│   └── generated_scenarios/           # User-created SIMULATED CSV files + metadata
├── reports/
│   ├── layer1_rule_events.csv
│   ├── layer2_replay_scores.csv
│   ├── layer3_combined_cal.csv
│   ├── layer3_combined_test.csv
│   └── layer3_summary.csv
├── docs/
│   ├── PROJECT_AUDIT.md
│   ├── PROJECT_ARCHITECTURE.md
│   ├── MODEL_INTEGRATION.md
│   ├── SCENARIO_GENERATION.md
│   ├── DETECTION_LOGIC.md
│   ├── API_DOCUMENTATION.md
│   ├── TESTING_REPORT.md
│   ├── IMPLEMENTATION_PROGRESS.md
│   ├── DEVELOPMENT_LOG.md
│   ├── FINAL_PROJECT_REPORT.md
│   └── FINAL_PROJECT_REPORT.docx
├── tests/
│   ├── test_model_integration.py
│   ├── test_layer1_rules.py
│   ├── test_layer2_anomaly.py
│   ├── test_layer3_engine.py
│   ├── test_scenarios.py
│   └── test_replay_and_api.py
└── README.md
```

---

## 2. Data & Detection Pipeline Architecture

```text
  Raw Observation (timestamp, ambient, current, voltage)
         │
         ├──► [1] Timestamp Gap & Validity Check (expected Δt = 15 min)
         │         │ (on gap != 15 min: reset Layer 1 counters, Layer 2 buffer, Layer 3 state)
         │         ▼
         ├──► [2] Layer 1: Independent Rule-Based Engine
         │         • 6 configurable rules (ambient warn/crit, current warn/crit, volt low/high)
         │         • ON/OFF hysteresis, persistence counters, hold, recovery
         │         • Outputs: active rule states, confirmed/recovered rule events
         │
         ├──► [3] Preprocessing & Rolling 96-Step Buffer
         │         • expected_temp = seasonal_baseline[month] (fallback 27.0)
         │         • temperature_deviation = ambient - expected_temp
         │         • Buffer holds contiguous valid 15-min steps (max 96)
         │         • If len < 96 -> status = "insufficient_history", valid_count = x/96
         │
         ├──► [4] Layer 2: Frozen LSTM Autoencoder (when buffer == 96)
         │         • StandardScaler.transform([[temp_dev, current, voltage]]) -> (1, 96, 3)
         │         • Keras LSTM Autoencoder predict -> reconstruction (1, 96, 3)
         │         • MSE per feature -> dominant_signal, reconstruction_error
         │         • Compare reconstruction_error >= 0.24316641199165895
         │
         └──► [5] Layer 3: Combined Alert Decision Engine
                   • Consumes Layer 1 active/confirmed events + Layer 2 outputs
                   • Separate tau_on, tau_off, n_enter, n_exit, min_hold, merge_gap
                   • Classifies event source: RULE_BASED | AI_BASED | COMBINED
                   • Persists to SQLite & exports to CSV reports
```

---

## 3. Session Isolation & Persistence Design

- Every replay execution creates a unique `session_id` (UUID4) paired with `case_id` in SQLite (`replay_sessions` table).
- All `observations`, `layer1_events`, `layer2_scores`, and `layer3_alerts` rows store `session_id` and `case_id` foreign keys so runs never collide.
- A single active replay controller manages playback via an `asyncio.Lock` and task cancellation, guaranteeing no duplicate concurrent replay loops.
- SQLite database file: `transformer_system/backend/transformer_monitoring.db`.
