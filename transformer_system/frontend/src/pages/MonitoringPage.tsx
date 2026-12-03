import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useReplay } from '../context/ReplayContext';
import { StatusBadge } from '../components/StatusBadge';
import { SensorTimeSeriesCharts } from '../components/SensorCharts';

export const MonitoringPage: React.FC = () => {
  const navigate = useNavigate();
  const { replay, observations, layer2Scores } = useReplay();
  const latest = replay.latest_observation;
  const l1Active = replay.latest_layer1?.active_rules || [];
  const l3Alert = replay.latest_layer3?.active_alert || null;
  const overallStatus = replay.latest_layer3?.current_severity || replay.latest_layer1?.highest_severity || 'NORMAL';

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">Transformer Monitoring</h1>
          <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
            Real-time replayed sensor readings, seasonal temperature deviation, and active alerts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge label={replay.data_label} />
          <StatusBadge label={overallStatus} />
          <button
            onClick={() => navigate('/laboratory')}
            className="px-3 py-1.5 rounded bg-teal-500/15 border border-teal-500/35 text-teal-200 text-[12px] cursor-pointer"
          >
            Control Replay
          </button>
        </div>
      </div>

      {/* Separate Ambient & Temperature Deviation KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Ambient Temperature</div>
          <div className="text-2xl font-semibold text-amber-300 mono-num mt-1">
            {latest ? `${latest.ambient.toFixed(2)} °C` : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Raw site sensor</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Temperature Deviation</div>
          <div className="text-2xl font-semibold text-teal-300 mono-num mt-1">
            {latest?.temperature_deviation != null
              ? `${latest.temperature_deviation >= 0 ? '+' : ''}${latest.temperature_deviation.toFixed(2)} °C`
              : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Baseline: {latest?.expected_temperature != null ? `${latest.expected_temperature.toFixed(1)} °C` : '--'}
          </div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Load Current</div>
          <div className="text-2xl font-semibold text-blue-300 mono-num mt-1">
            {latest ? `${latest.current.toFixed(2)} A` : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Warn 145 A · Crit 175 A</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Line Voltage</div>
          <div className="text-2xl font-semibold text-purple-300 mono-num mt-1">
            {latest ? `${latest.voltage.toFixed(2)} V` : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Normal band 220–255 V</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">AI Window Readiness</div>
          <div className="text-[15px] font-semibold text-white mono-num mt-1.5">
            {replay.ai_readiness_message}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            {replay.model_ready && replay.latest_layer2?.reconstruction_error != null
              ? `Err ${replay.latest_layer2.reconstruction_error.toFixed(4)} (${replay.latest_layer2.is_anomaly ? 'ANOMALY' : 'NORMAL'})`
              : 'Waiting for 96 contiguous steps'}
          </div>
        </div>
      </div>

      {/* Dynamic Trends */}
      <SensorTimeSeriesCharts observations={observations} scores={layer2Scores} />

      {/* Active Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="eng-panel p-4">
          <h2 className="text-[14px] font-medium text-white mb-3">
            Active Layer 1 Rules ({l1Active.length})
          </h2>
          {l1Active.length === 0 ? (
            <div className="text-[12.5px] text-[#98a2b3] py-4">
              No active Layer 1 rule violations at current step.
            </div>
          ) : (
            <div className="space-y-2">
              {l1Active.map((r) => (
                <div key={r.rule} className="eng-subpanel p-3 flex items-center justify-between">
                  <div>
                    <div className="text-[13px] font-medium text-white">{r.rule_label}</div>
                    <div className="text-[11.5px] text-[#98a2b3] mono-num">
                      Value: {r.value} · ON: {r.on_threshold} · OFF: {r.off_threshold}
                    </div>
                  </div>
                  <StatusBadge label={r.severity} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="eng-panel p-4">
          <h2 className="text-[14px] font-medium text-white mb-3">
            Active Layer 3 Combined Alert
          </h2>
          {!l3Alert ? (
            <div className="text-[12.5px] text-[#98a2b3] py-4">
              No active Layer 3 combined alert at current step.
            </div>
          ) : (
            <div className="eng-subpanel p-3 space-y-2">
              <div className="flex items-center justify-between">
                <span className="mono-num text-[13px] text-white font-medium">{l3Alert.event_id}</span>
                <div className="flex items-center gap-2">
                  <StatusBadge label={l3Alert.source} />
                  <StatusBadge label={l3Alert.severity} />
                </div>
              </div>
              <div className="text-[12px] text-[#98a2b3] mono-num">
                Start: {l3Alert.start} · Duration: {l3Alert.duration_minutes} min
              </div>
              <div className="text-[12px] text-slate-300">
                Rules: {l3Alert.rules_triggered.length ? l3Alert.rules_triggered.join(', ') : 'None'} · Dominant AI Signal: {l3Alert.dominant_signal || 'N/A'}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
