import React, { useEffect, useState } from 'react';
import { Pause, Play, RotateCcw, Square } from 'lucide-react';
import { useReplay } from '../context/ReplayContext';
import type { PlaybackSpeed, ScenarioMeta } from '../types/monitoring';
import { StatusBadge } from '../components/StatusBadge';
import { SensorTimeSeriesCharts } from '../components/SensorCharts';

const SPEEDS: PlaybackSpeed[] = ['1x', '2x', '5x', '10x', 'Fast'];

export const LaboratoryPage: React.FC = () => {
  const {
    replay,
    observations,
    layer2Scores,
    scenarios,
    startReplay,
    pauseReplay,
    resumeReplay,
    stopReplay,
    resetReplay,
    changeSpeed,
  } = useReplay();

  const [selectedCaseId, setSelectedCaseId] = useState<string>('CASE_01');
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');

  useEffect(() => {
    if (replay.case_id) {
      setSelectedCaseId(replay.case_id);
    } else if (scenarios.length > 0 && !scenarios.some((s) => s.case_id === selectedCaseId)) {
      setSelectedCaseId(scenarios[0].case_id);
    }
  }, [replay.case_id, scenarios, selectedCaseId]);

  const categories = ['ALL', ...Array.from(new Set(scenarios.map((s) => s.category)))];
  const filteredScenarios = scenarios.filter((s) =>
    categoryFilter === 'ALL' ? true : s.category === categoryFilter
  );
  const selectedMeta: ScenarioMeta | undefined = scenarios.find(
    (s) => s.case_id === selectedCaseId
  );

  const l2 = replay.latest_layer2;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Transformer Scenario Laboratory</h1>
        <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
          Select any of the 20 prepared scenarios or custom generated simulations and replay chronologically through Layers 1, 2, and 3.
        </p>
      </div>

      {/* Top Layout: Scenario Selector + Replay Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Scenario Picker (5 cols) */}
        <div className="lg:col-span-5 eng-panel p-4 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-[14px] font-medium text-white">Scenario Catalog ({filteredScenarios.length})</h2>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="px-2.5 py-1 rounded bg-[#0e1116] border border-[#2d3646] text-[11.5px] text-slate-200"
            >
              {categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="max-h-72 overflow-y-auto space-y-1.5 pr-1">
            {filteredScenarios.map((sc) => {
              const active = sc.case_id === selectedCaseId;
              return (
                <button
                  key={sc.case_id}
                  onClick={() => setSelectedCaseId(sc.case_id)}
                  className={`w-full text-left p-2.5 rounded border transition-colors cursor-pointer ${
                    active
                      ? 'bg-[#1c2533] border-teal-500/50'
                      : 'bg-[#11151c] border-[#242b38] hover:border-[#394357]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[12.5px] font-medium text-white">
                      <span className="mono-num text-teal-300 mr-1.5">{sc.case_id}</span>
                      {sc.name}
                    </span>
                    <StatusBadge label={sc.data_label} />
                  </div>
                  <div className="text-[11px] text-[#98a2b3] mt-1 line-clamp-2">
                    {sc.description}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Controls & Live Telemetry Readout (7 cols) */}
        <div className="lg:col-span-7 eng-panel p-4 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="text-[14.5px] font-semibold text-white">
                  {selectedMeta ? `${selectedMeta.case_id}: ${selectedMeta.name}` : 'Select a scenario'}
                </div>
                <div className="text-[11.5px] text-[#98a2b3] mt-0.5">
                  {selectedMeta?.category} · {selectedMeta?.observation_count || 0} observations (15-min interval)
                </div>
              </div>
              {selectedMeta && <StatusBadge label={selectedMeta.data_label} />}
            </div>

            {selectedMeta && (
              <div className="eng-subpanel p-2.5 text-[11.5px] text-slate-300">
                <strong className="text-slate-100">Modification / Origin:</strong> {selectedMeta.description}
              </div>
            )}

            {/* Playback Buttons & Speed */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => void startReplay(selectedCaseId, replay.speed)}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-teal-500 text-slate-950 font-medium text-[12.5px] hover:bg-teal-400 cursor-pointer"
                >
                  <Play className="w-3.5 h-3.5" />
                  Start
                </button>
                {replay.status === 'running' ? (
                  <button
                    onClick={() => void pauseReplay()}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#1b202b] border border-[#394357] text-slate-200 text-[12.5px] cursor-pointer"
                  >
                    <Pause className="w-3.5 h-3.5" />
                    Pause
                  </button>
                ) : (
                  <button
                    onClick={() => void resumeReplay()}
                    disabled={replay.status !== 'paused'}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#1b202b] border border-[#394357] text-slate-200 text-[12.5px] disabled:opacity-40 cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5" />
                    Resume
                  </button>
                )}
                <button
                  onClick={() => void stopReplay()}
                  disabled={replay.status !== 'running' && replay.status !== 'paused'}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#1b202b] border border-[#394357] text-slate-200 text-[12.5px] disabled:opacity-40 cursor-pointer"
                >
                  <Square className="w-3.5 h-3.5" />
                  Stop
                </button>
                <button
                  onClick={() => void resetReplay(selectedCaseId)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#1b202b] border border-[#394357] text-slate-200 text-[12.5px] cursor-pointer"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  Reset
                </button>
              </div>

              <div className="flex items-center gap-1">
                <span className="text-[11.5px] text-[#98a2b3] mr-1">Speed:</span>
                {SPEEDS.map((sp) => (
                  <button
                    key={sp}
                    onClick={() => void changeSpeed(sp)}
                    className={`px-2 py-1 rounded text-[11.5px] mono-num border cursor-pointer ${
                      replay.speed === sp
                        ? 'bg-teal-500/20 border-teal-500/50 text-teal-200'
                        : 'bg-[#11151c] border-[#282f3d] text-[#98a2b3] hover:text-white'
                    }`}
                  >
                    {sp}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Progress Bar & Layer Readouts */}
          <div className="space-y-3">
            <div>
              <div className="flex items-center justify-between text-[11.5px] mb-1">
                <span className="text-[#98a2b3]">
                  Replay Progress ({replay.processed_observations}/{replay.total_observations} steps)
                </span>
                <span className="mono-num text-white">{replay.progress_pct}%</span>
              </div>
              <div className="w-full h-2 rounded bg-[#0e1116] overflow-hidden border border-[#262d3b]">
                <div
                  className="h-full bg-teal-400 transition-all duration-150"
                  style={{ width: `${replay.progress_pct}%` }}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-[12px]">
              <div className="eng-subpanel p-2.5">
                <div className="text-[#98a2b3] text-[11px]">AI Readiness</div>
                <div className={`mono-num font-medium mt-0.5 ${replay.model_ready ? 'text-emerald-300' : 'text-amber-300'}`}>
                  {replay.ai_readiness_message}
                </div>
              </div>
              <div className="eng-subpanel p-2.5">
                <div className="text-[#98a2b3] text-[11px]">Layer 2 AI Output</div>
                <div className="mono-num font-medium mt-0.5 text-white">
                  {l2?.model_ready && l2.reconstruction_error != null
                    ? `${l2.reconstruction_error.toFixed(4)} (${l2.is_anomaly ? 'ANOMALY' : 'NORMAL'})`
                    : 'Insufficient history'}
                </div>
              </div>
              <div className="eng-subpanel p-2.5">
                <div className="text-[#98a2b3] text-[11px]">Layer 1 Rule Events</div>
                <div className="mono-num font-medium mt-0.5 text-amber-300">
                  {replay.counts.layer1_events} ({replay.counts.layer1_active} active)
                </div>
              </div>
              <div className="eng-subpanel p-2.5">
                <div className="text-[#98a2b3] text-[11px]">Layer 3 Alerts</div>
                <div className="mono-num font-medium mt-0.5 text-red-300">
                  {replay.counts.layer3_alerts} ({replay.latest_layer3?.current_source || 'NONE'})
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Dynamic Sensor & AI Charts */}
      <SensorTimeSeriesCharts observations={observations} scores={layer2Scores} />

      {/* Completion Summary */}
      {replay.summary && (
        <div className="eng-panel p-4 border-teal-500/35">
          <h2 className="text-[14px] font-medium text-teal-300 mb-3">
            Replay Completion Summary — {replay.summary.case_id}
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 text-[12px]">
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3]">Valid Windows</div>
              <div className="mono-num text-white font-semibold mt-0.5">{replay.summary.valid_windows_evaluated}</div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3]">Rule Events</div>
              <div className="mono-num text-amber-300 font-semibold mt-0.5">{replay.summary.layer1_rule_events}</div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3]">AI Anomalies</div>
              <div className="mono-num text-cyan-300 font-semibold mt-0.5">{replay.summary.layer2_anomalies}</div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3]">Max Rec Error</div>
              <div className="mono-num text-white font-semibold mt-0.5">
                {replay.summary.max_reconstruction_error?.toFixed(4) ?? '--'}
              </div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3]">Top AI Signal</div>
              <div className="mono-num text-white font-semibold mt-0.5">
                {replay.summary.top_anomalous_signal || 'None'}
              </div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3]">L3 Combined / Total</div>
              <div className="mono-num text-red-300 font-semibold mt-0.5">
                {replay.summary.layer3_combined} / {replay.summary.layer3_total_alerts}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Event Timelines */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="eng-panel p-4">
          <h2 className="text-[14px] font-medium text-white mb-3">
            Layer 1 Rule Event Timeline ({replay.layer1_events.length})
          </h2>
          {replay.layer1_events.length === 0 ? (
            <div className="text-[12px] text-[#98a2b3] py-4">No rule events recorded in this session yet.</div>
          ) : (
            <div className="max-h-60 overflow-y-auto space-y-2">
              {replay.layer1_events.map((ev, i) => (
                <div key={`${ev.rule}-${ev.first_hit}-${i}`} className="eng-subpanel p-2.5 text-[12px] flex items-center justify-between">
                  <div>
                    <div className="font-medium text-white">{ev.rule_label || ev.rule}</div>
                    <div className="text-[11px] text-[#98a2b3] mono-num">
                      Hit: {ev.first_hit.slice(0, 16)} · Confirm: {ev.confirm.slice(0, 16)} · End: {ev.end ? ev.end.slice(0, 16) : 'OPEN'} ({ev.duration_minutes} min)
                    </div>
                  </div>
                  <StatusBadge label={ev.severity} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="eng-panel p-4">
          <h2 className="text-[14px] font-medium text-white mb-3">
            Layer 3 Combined Alert Timeline ({replay.layer3_alerts.length})
          </h2>
          {replay.layer3_alerts.length === 0 ? (
            <div className="text-[12px] text-[#98a2b3] py-4">No Layer 3 alerts recorded in this session yet.</div>
          ) : (
            <div className="max-h-60 overflow-y-auto space-y-2">
              {replay.layer3_alerts.map((al) => (
                <div key={al.event_id} className="eng-subpanel p-2.5 text-[12px] flex items-center justify-between gap-2">
                  <div>
                    <div className="font-medium text-white mono-num">{al.event_id}</div>
                    <div className="text-[11px] text-[#98a2b3] mono-num">
                      {al.start.slice(0, 16)} → {al.end ? al.end.slice(0, 16) : 'OPEN'} ({al.duration_minutes} min)
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <StatusBadge label={al.source} />
                    <StatusBadge label={al.severity} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
