import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { useReplay } from '../context/ReplayContext';
import { StatusBadge } from '../components/StatusBadge';

export const CombinedAlertsPage: React.FC = () => {
  const { replay } = useReplay();
  const [sourceFilter, setSourceFilter] = useState<string>('ALL');
  const [backendAlerts, setBackendAlerts] = useState<any[]>([]);

  useEffect(() => {
    void api
      .getLayer3Alerts(sourceFilter === 'ALL' ? undefined : { source: sourceFilter })
      .then((res) => setBackendAlerts(res.alerts || []))
      .catch(() => null);
  }, [sourceFilter, replay.status, replay.counts.layer3_alerts]);

  const liveOrPersisted =
    replay.layer3_alerts.length > 0
      ? replay.layer3_alerts.filter((a) => sourceFilter === 'ALL' || a.source === sourceFilter)
      : backendAlerts;

  const counts = {
    total: liveOrPersisted.length,
    RULE_BASED: liveOrPersisted.filter((a) => a.source === 'RULE_BASED').length,
    AI_BASED: liveOrPersisted.filter((a) => a.source === 'AI_BASED').length,
    COMBINED: liveOrPersisted.filter((a) => a.source === 'COMBINED').length,
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">Combined Alerts (Layer 3)</h1>
          <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
            Unified decision engine preserving Rule-only, AI-only, and Combined events with hysteresis, hold, and merge-gap logic.
          </p>
        </div>

        <div className="flex items-center gap-1.5">
          {['ALL', 'RULE_BASED', 'AI_BASED', 'COMBINED'].map((src) => (
            <button
              key={src}
              onClick={() => setSourceFilter(src)}
              className={`px-3 py-1.5 rounded text-[12px] border cursor-pointer ${
                sourceFilter === src
                  ? 'bg-teal-500/20 border-teal-500/50 text-teal-200'
                  : 'bg-[#151921] border-[#282f3d] text-[#98a2b3] hover:text-white'
              }`}
            >
              {src}
            </button>
          ))}
        </div>
      </div>

      {/* Summary Counts */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Displayed Alerts</div>
          <div className="text-2xl font-semibold text-white mono-num mt-1">{counts.total}</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">RULE_BASED</div>
          <div className="text-2xl font-semibold text-amber-300 mono-num mt-1">{counts.RULE_BASED}</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">AI_BASED</div>
          <div className="text-2xl font-semibold text-cyan-300 mono-num mt-1">{counts.AI_BASED}</div>
        </div>
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">COMBINED</div>
          <div className="text-2xl font-semibold text-red-300 mono-num mt-1">{counts.COMBINED}</div>
        </div>
      </div>

      {/* Alert Table */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">Combined Alert Timeline</h2>
        {liveOrPersisted.length === 0 ? (
          <div className="text-[12.5px] text-[#98a2b3] py-6 text-center">
            No alerts match the selected filter.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                  <th className="py-2 pr-3">Event ID</th>
                  <th className="py-2 pr-3">Case</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Severity</th>
                  <th className="py-2 pr-3">Start</th>
                  <th className="py-2 pr-3">End</th>
                  <th className="py-2 pr-3">Duration</th>
                  <th className="py-2 pr-3">Rules / Dominant AI</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#202633] mono-num">
                {liveOrPersisted.map((al: any, i: number) => (
                  <tr key={`${al.event_id}-${i}`}>
                    <td className="py-2 pr-3 text-white">{al.event_id}</td>
                    <td className="py-2 pr-3 text-slate-300">{al.case_id}</td>
                    <td className="py-2 pr-3"><StatusBadge label={al.source} /></td>
                    <td className="py-2 pr-3"><StatusBadge label={al.severity} /></td>
                    <td className="py-2 pr-3 text-slate-300">{String(al.start || al.start_ts).slice(0, 16)}</td>
                    <td className="py-2 pr-3 text-slate-300">
                      {al.end || al.end_ts ? String(al.end || al.end_ts).slice(0, 16) : 'OPEN'}
                    </td>
                    <td className="py-2 pr-3 text-slate-300">{al.duration_minutes} min</td>
                    <td className="py-2 pr-3 text-slate-300 font-sans">
                      {(al.rules_triggered || []).join(', ') || 'No rules'}
                      {al.dominant_signal ? ` · AI: ${al.dominant_signal}` : ''}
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
