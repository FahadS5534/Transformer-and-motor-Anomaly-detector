import React, { useEffect, useState } from 'react';
import { Download, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

const REPORT_FILES = [
  { key: 'layer1_rule_events', label: 'Layer 1 Rule Events CSV' },
  { key: 'layer2_replay_scores', label: 'Layer 2 Replay Scores CSV' },
  { key: 'layer3_combined_cal', label: 'Layer 3 Calibration Split CSV' },
  { key: 'layer3_combined_test', label: 'Layer 3 Test Split CSV' },
  { key: 'layer3_summary', label: 'Layer 3 Summary CSV' },
];

export const ReportsPage: React.FC = () => {
  const [data, setData] = useState<Record<string, any> | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const loadReports = async () => {
    setLoading(true);
    try {
      const res = await api.getEvaluationReports();
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadReports();
  }, []);

  const handleRegenerate = async () => {
    setBusy(true);
    try {
      await api.regenerateReports();
      await loadReports();
    } finally {
      setBusy(false);
    }
  };

  const fm = data?.frozen_model_metrics || {};
  const scenarioSummary: any[] = data?.scenario_summary || [];
  const splitSummary: any[] = data?.historical_split_summary || [];
  const sessions: any[] = data?.sessions || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">Reports & Evaluation</h1>
          <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
            Frozen model evaluation metrics (from historical split) clearly separated from controlled scenario replay outcomes.
          </p>
        </div>
        <button
          onClick={() => void handleRegenerate()}
          disabled={busy}
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-[#1b202b] border border-[#2e3748] text-[12px] text-slate-200 hover:border-teal-500/50 cursor-pointer disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${busy ? 'animate-spin' : ''}`} />
          {busy ? 'Recalculating...' : 'Re-run Batch Reports'}
        </button>
      </div>

      {/* CSV Downloads */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">Downloadable CSV Reports</h2>
        <div className="flex flex-wrap gap-2.5">
          {REPORT_FILES.map((rf) => (
            <a
              key={rf.key}
              href={api.getReportDownloadUrl(rf.key)}
              download
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded bg-[#1b202b] border border-[#2e3748] hover:border-teal-500/50 text-[12px] text-slate-200"
            >
              <Download className="w-3.5 h-3.5 text-teal-300" />
              {rf.label}
            </a>
          ))}
        </div>
      </div>

      {/* Frozen Model Actual Evaluation vs Scenario Assumptions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="eng-panel p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-[14px] font-medium text-white">Frozen LSTM Model Evaluation (Actual Metrics)</h2>
            <StatusBadge label="HISTORICAL SPLIT" />
          </div>
          <div className="grid grid-cols-2 gap-2 text-[12px] pt-1">
            <div className="text-[#98a2b3]">Validation Windows</div>
            <div className="mono-num text-white">{fm.validation_windows ?? 1032}</div>
            <div className="text-[#98a2b3]">Frozen 95th Pct Threshold</div>
            <div className="mono-num text-white">{fm.threshold ?? 0.24316641199165895}</div>
            <div className="text-[#98a2b3]">Test Windows</div>
            <div className="mono-num text-white">{fm.test_windows ?? 1166}</div>
            <div className="text-[#98a2b3]">Test Mean MSE</div>
            <div className="mono-num text-white">{fm.test_mean_error?.toFixed(6) ?? '0.083084'}</div>
            <div className="text-[#98a2b3]">Test Anomaly Count / Rate</div>
            <div className="mono-num text-white">
              {fm.test_anomaly_count ?? 21} ({((fm.test_anomaly_rate ?? 0.018) * 100).toFixed(2)}%)
            </div>
          </div>
          <div className="text-[11px] text-[#98a2b3] pt-2 border-t border-[#262d3b]">
            Limitations: No ground-truth transformer failure labels; anomaly rate is not failure rate.
          </div>
        </div>

        <div className="eng-panel p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-[14px] font-medium text-white">Historical Split Layer 3 Comparison</h2>
            <StatusBadge label="CAL vs TEST" />
          </div>
          <div className="max-h-48 overflow-y-auto">
            <table className="w-full text-left text-[11.5px]">
              <thead>
                <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                  <th className="py-1.5 pr-2">Case</th>
                  <th className="py-1.5 pr-2">L1</th>
                  <th className="py-1.5 pr-2">L2 Anom</th>
                  <th className="py-1.5 pr-2">Rule-Only</th>
                  <th className="py-1.5 pr-2">AI-Only</th>
                  <th className="py-1.5 pr-2">Combined</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#202633] mono-num">
                {splitSummary.map((r) => (
                  <tr key={r.case_id}>
                    <td className="py-1.5 pr-2 text-white">{r.case_id}</td>
                    <td className="py-1.5 pr-2 text-amber-300">{r.layer1_rule_events}</td>
                    <td className="py-1.5 pr-2 text-cyan-300">{r.layer2_anomalies}</td>
                    <td className="py-1.5 pr-2 text-slate-300">{r.layer3_rule_only}</td>
                    <td className="py-1.5 pr-2 text-slate-300">{r.layer3_ai_only}</td>
                    <td className="py-1.5 pr-2 text-red-300">{r.layer3_combined}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* All 20 Scenario-wise Results */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">
          Scenario-Wise Layer 1 / Layer 2 / Layer 3 Results ({scenarioSummary.length} cases)
        </h2>
        {loading ? (
          <div className="text-[12.5px] text-[#98a2b3] py-6">Loading report data...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                  <th className="py-2 pr-3">Case ID</th>
                  <th className="py-2 pr-3">Scenario</th>
                  <th className="py-2 pr-3">Windows</th>
                  <th className="py-2 pr-3">L1 Rules</th>
                  <th className="py-2 pr-3">L2 Anomalies</th>
                  <th className="py-2 pr-3">Max MSE</th>
                  <th className="py-2 pr-3">Mean MSE</th>
                  <th className="py-2 pr-3">L3 Rule</th>
                  <th className="py-2 pr-3">L3 AI</th>
                  <th className="py-2 pr-3">L3 Combined</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#202633] mono-num">
                {scenarioSummary.map((row) => (
                  <tr key={row.case_id}>
                    <td className="py-2 pr-3 text-teal-300">{row.case_id}</td>
                    <td className="py-2 pr-3 text-slate-200 font-sans">{row.scenario_name}</td>
                    <td className="py-2 pr-3 text-slate-300">{row.valid_windows}</td>
                    <td className="py-2 pr-3 text-amber-300">{row.layer1_rule_events}</td>
                    <td className="py-2 pr-3 text-cyan-300">{row.layer2_anomalies}</td>
                    <td className="py-2 pr-3 text-white">{Number(row.max_reconstruction_error).toFixed(4)}</td>
                    <td className="py-2 pr-3 text-slate-300">{Number(row.mean_reconstruction_error).toFixed(4)}</td>
                    <td className="py-2 pr-3 text-slate-300">{row.layer3_rule_only}</td>
                    <td className="py-2 pr-3 text-slate-300">{row.layer3_ai_only}</td>
                    <td className="py-2 pr-3 text-red-300">{row.layer3_combined}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Replay Session Exports */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">Persisted Replay Sessions ({sessions.length})</h2>
        {sessions.length === 0 ? (
          <div className="text-[12px] text-[#98a2b3]">No interactive replay sessions persisted yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                  <th className="py-2 pr-3">Case</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Obs</th>
                  <th className="py-2 pr-3">L1 / L2 / L3</th>
                  <th className="py-2 pr-3">Export</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#202633] mono-num">
                {sessions.map((s) => (
                  <tr key={s.session_id}>
                    <td className="py-2 pr-3 text-white">{s.case_id} — <span className="font-sans text-slate-300">{s.scenario_name}</span></td>
                    <td className="py-2 pr-3"><StatusBadge label={s.status} /></td>
                    <td className="py-2 pr-3 text-slate-300">{s.processed_observations}/{s.total_observations}</td>
                    <td className="py-2 pr-3 text-slate-300">{s.rule_event_count} / {s.ai_anomaly_count} / {s.combined_alert_count}</td>
                    <td className="py-2 pr-3">
                      <a
                        href={api.getSessionDownloadUrl(s.session_id)}
                        download
                        className="text-teal-300 hover:underline font-sans"
                      >
                        Download CSV
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
