import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Play, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { motorApi } from '../services/motorApi';
import { useReplay } from '../context/ReplayContext';
import { useMotor } from '../context/MotorContext';
import { StatusBadge } from '../components/StatusBadge';

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const { replay, scenarios, startReplay } = useReplay();
  const { source: motorSource, overview: motorOv, health: motorHealth, devices } = useMotor();
  const [overview, setOverview] = useState<Record<string, any> | null>(null);
  const [unified, setUnified] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadOverview = async () => {
    setLoading(true);
    setError(null);
    try {
      const [data, uni] = await Promise.all([
        api.getOverview(),
        motorApi.getUnifiedOverview('motor-A', motorSource).catch(() => null),
      ]);
      setOverview(data);
      setUnified(uni);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load overview');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadOverview();
  }, [replay.status, replay.processed_observations, motorSource]);

  const metrics = overview?.metrics || {};
  const dist = metrics.alert_distribution || { RULE_BASED: 0, AI_BASED: 0, COMBINED: 0 };
  const distData = [
    { source: 'RULE_BASED', count: dist.RULE_BASED || 0 },
    { source: 'AI_BASED', count: dist.AI_BASED || 0 },
    { source: 'COMBINED', count: dist.COMBINED || 0 },
  ];

  const recentAlerts: any[] = metrics.recent_layer3_alerts || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">Overview Dashboard</h1>
          <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
            Live backend summary across persisted replay sessions, Layer 1 rules, Layer 2 LSTM Autoencoder, and Layer 3 combined alerts.
          </p>
        </div>
        <button
          onClick={() => void loadOverview()}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#1b202b] border border-[#2e3748] text-[12px] text-slate-200 hover:border-teal-500/50 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-3 rounded bg-red-500/15 border border-red-500/35 text-red-200 text-[12.5px]">
          {error}
        </div>
      )}

      {/* Unified Equipment Summary (Transformer + Motor) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="eng-panel p-4 space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="text-[14px] font-semibold text-white">Transformer Monitoring Module</h2>
            <div className="flex items-center gap-1.5">
              <StatusBadge label={replay.data_label || 'SIMULATED'} />
              <StatusBadge label={replay.latest_layer3?.current_severity || 'NORMAL'} />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-2 text-[12px]">
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3] text-[11px]">Replay State</div>
              <div className="mono-num text-white font-medium mt-0.5">{replay.status.toUpperCase()}</div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3] text-[11px]">AI Window</div>
              <div className="mono-num text-teal-300 font-medium mt-0.5">
                {replay.valid_observations}/{replay.required_observations}
              </div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3] text-[11px]">L3 Alerts</div>
              <div className="mono-num text-red-300 font-medium mt-0.5">{metrics.total_combined_alerts ?? 0}</div>
            </div>
          </div>
          <div className="flex justify-end">
            <button
              onClick={() => navigate('/monitoring')}
              className="text-[12px] text-teal-300 hover:underline cursor-pointer"
            >
              Open Transformer Monitoring →
            </button>
          </div>
        </div>

        <div className="eng-panel p-4 space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="text-[14px] font-semibold text-white">Motor Monitoring &amp; IoT Module</h2>
            <div className="flex items-center gap-1.5">
              <StatusBadge label={motorOv?.effective_status || (motorSource === 'LIVE' ? 'OFFLINE' : motorSource)} />
              <StatusBadge label={motorOv?.motor_state || 'OFF'} />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-2 text-[12px]">
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3] text-[11px]">Motor Health ({motorSource})</div>
              <div className="mono-num text-white font-medium mt-0.5">
                {motorHealth ? `${motorHealth.score.toFixed(1)} (${motorHealth.band})` : '--'}
              </div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3] text-[11px]">ESP32 Node</div>
              <div className="mono-num text-white font-medium mt-0.5">
                {devices[0]?.status || 'OFFLINE'}
              </div>
            </div>
            <div className="eng-subpanel p-2.5">
              <div className="text-[#98a2b3] text-[11px]">Active Motor Alerts</div>
              <div className="mono-num text-amber-300 font-medium mt-0.5">
                {motorOv?.active_alerts?.length ?? 0}
              </div>
            </div>
          </div>
          <div className="flex items-center justify-between text-[11px] text-[#98a2b3]">
            <span>
              {unified?.motor_simulation_health
                ? `Latest Simulation Health: ${Number(unified.motor_simulation_health.score).toFixed(1)} (SYNTHETIC)`
                : 'Sources isolated: LIVE, SIMULATION, REPLAY, RECORDED'}
            </span>
            <button
              onClick={() => navigate('/motor')}
              className="text-[12px] text-teal-300 hover:underline cursor-pointer"
            >
              Open Motor Dashboard →
            </button>
          </div>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Simulation Cases</div>
          <div className="text-2xl font-semibold text-white mono-num mt-1">
            {overview?.total_scenarios_count ?? scenarios.length}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            {overview?.prepared_scenarios_count ?? 20} prepared · {overview?.generated_scenarios_count ?? 0} custom
          </div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Layer 1 Rule Events</div>
          <div className="text-2xl font-semibold text-amber-300 mono-num mt-1">
            {metrics.total_rule_events ?? 0}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">Persisted across sessions</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Layer 2 AI Anomalies</div>
          <div className="text-2xl font-semibold text-cyan-300 mono-num mt-1">
            {metrics.total_ai_anomalies ?? 0}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            of {metrics.total_ai_windows ?? 0} evaluated windows
          </div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Layer 3 Combined Alerts</div>
          <div className="text-2xl font-semibold text-red-300 mono-num mt-1">
            {metrics.total_combined_alerts ?? 0}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Across {metrics.total_sessions ?? 0} replay runs
          </div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Current Monitoring Status</div>
          <div className="mt-1.5 flex items-center gap-2">
            <StatusBadge label={replay.latest_layer3?.current_severity || 'NORMAL'} />
            <span className="text-[12px] mono-num text-slate-200">{replay.status.toUpperCase()}</span>
          </div>
          <div className="text-[11px] text-slate-400 mt-1.5 truncate">
            {replay.case_id ? `${replay.case_id} (${replay.progress_pct}%)` : 'No active replay'}
          </div>
        </div>
      </div>

      {/* Distribution & Recent Event History */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-5 eng-panel p-4">
          <h2 className="text-[14px] font-medium text-white mb-3">
            Layer 3 Detection Source Distribution
          </h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={distData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <CartesianGrid stroke="#252c38" strokeDasharray="3 3" />
                <XAxis dataKey="source" stroke="#98a2b3" fontSize={11} />
                <YAxis stroke="#98a2b3" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#12161e',
                    border: '1px solid #394357',
                    borderRadius: '6px',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" name="Alerts" fill="#2dd4bf" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-7 eng-panel p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-[14px] font-medium text-white">Recent Layer 3 Event History</h2>
            <button
              onClick={() => navigate('/combined-alerts')}
              className="text-[12px] text-teal-300 hover:underline cursor-pointer"
            >
              View all alerts →
            </button>
          </div>
          {loading && recentAlerts.length === 0 ? (
            <div className="text-[12.5px] text-[#98a2b3] py-8 text-center">Loading events...</div>
          ) : recentAlerts.length === 0 ? (
            <div className="text-[12.5px] text-[#98a2b3] py-8 text-center border border-dashed border-[#2b3342] rounded">
              No persisted replay alerts yet. Run any scenario in the Scenario Laboratory to populate session history.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[12px]">
                <thead>
                  <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                    <th className="py-2 pr-3">Case</th>
                    <th className="py-2 pr-3">Source</th>
                    <th className="py-2 pr-3">Severity</th>
                    <th className="py-2 pr-3">Start</th>
                    <th className="py-2 pr-3">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#202633]">
                  {recentAlerts.slice(0, 7).map((al, i) => (
                    <tr key={`${al.event_id}-${i}`}>
                      <td className="py-2 pr-3 mono-num text-white">{al.case_id}</td>
                      <td className="py-2 pr-3"><StatusBadge label={al.source} /></td>
                      <td className="py-2 pr-3"><StatusBadge label={al.severity} /></td>
                      <td className="py-2 pr-3 mono-num text-slate-300">{String(al.start_ts || al.start).slice(0, 16)}</td>
                      <td className="py-2 pr-3 mono-num text-slate-300">{al.duration_minutes} min</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Scenario Overview */}
      <div className="eng-panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-[14px] font-medium text-white">Scenario Overview</h2>
          <button
            onClick={() => navigate('/laboratory')}
            className="text-[12px] text-teal-300 hover:underline cursor-pointer"
          >
            Open Scenario Laboratory →
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[12px]">
            <thead>
              <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                <th className="py-2 pr-3">Case ID</th>
                <th className="py-2 pr-3">Scenario</th>
                <th className="py-2 pr-3">Category</th>
                <th className="py-2 pr-3">Origin</th>
                <th className="py-2 pr-3">Obs</th>
                <th className="py-2 pr-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#202633]">
              {scenarios.slice(0, 10).map((sc) => (
                <tr key={sc.case_id}>
                  <td className="py-2 pr-3 mono-num text-white">{sc.case_id}</td>
                  <td className="py-2 pr-3 text-slate-200">{sc.name}</td>
                  <td className="py-2 pr-3 text-[#98a2b3]">{sc.category}</td>
                  <td className="py-2 pr-3"><StatusBadge label={sc.data_label} /></td>
                  <td className="py-2 pr-3 mono-num text-slate-300">{sc.observation_count}</td>
                  <td className="py-2 pr-3">
                    <button
                      onClick={() => {
                        void startReplay(sc.case_id, '5x');
                        navigate('/laboratory');
                      }}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-teal-500/15 border border-teal-500/35 text-teal-200 hover:bg-teal-500/25 cursor-pointer"
                    >
                      <Play className="w-3 h-3" />
                      Replay
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
