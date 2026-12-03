import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { useReplay } from '../context/ReplayContext';
import { StatusBadge } from '../components/StatusBadge';

export const RulesPage: React.FC = () => {
  const { replay } = useReplay();
  const [rulesData, setRulesData] = useState<Record<string, any> | null>(null);

  useEffect(() => {
    void api.getLayer1Rules().then(setRulesData).catch(() => null);
  }, [replay.status, replay.processed_observations]);

  const configured = rulesData?.configured_rules || {};
  const activeRules = replay.latest_layer1?.active_rules || [];
  const events = replay.layer1_events.length ? replay.layer1_events : rulesData?.events || [];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Rule-Based Monitoring (Layer 1)</h1>
        <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
          Independent operational rules with ON/OFF hysteresis, persistence counters, minimum hold, and recovery confirmation. Thresholds are derived from dataset quantiles, not certified electrical nameplate ratings.
        </p>
      </div>

      {/* Configured Threshold Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {Object.entries(configured).map(([key, r]: [string, any]) => {
          const isActive = activeRules.some((a) => a.rule === key);
          return (
            <div key={key} className={`eng-panel p-4 space-y-2 ${isActive ? 'border-amber-500/50' : ''}`}>
              <div className="flex items-center justify-between">
                <span className="text-[13.5px] font-medium text-white">{r.label}</span>
                <div className="flex items-center gap-1.5">
                  <StatusBadge label={r.severity} />
                  <StatusBadge label={isActive ? 'ACTIVE' : r.enabled ? 'ARMED' : 'DISABLED'} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-1.5 text-[11.5px] text-[#98a2b3] mono-num pt-1">
                <div>ON: {r.direction === 'low' ? '≤' : '≥'} {r.on_threshold} {r.unit}</div>
                <div>OFF: {r.direction === 'low' ? '≥' : '≤'} {r.off_threshold} {r.unit}</div>
                <div>Persistence: {r.persistence_steps} steps</div>
                <div>Hold / Recov: {r.min_hold_steps} / {r.recovery_steps}</div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Active Rules Now */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">
          Currently Active Rules ({activeRules.length})
        </h2>
        {activeRules.length === 0 ? (
          <div className="text-[12.5px] text-[#98a2b3]">No Layer 1 rules are currently triggered.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {activeRules.map((ar) => (
              <div key={ar.rule} className="eng-subpanel p-3 flex items-center justify-between">
                <div>
                  <div className="text-[13px] font-medium text-white">{ar.rule_label}</div>
                  <div className="text-[11.5px] text-[#98a2b3] mono-num">
                    Current: {ar.value} · Hold steps: {ar.hold_steps_elapsed} · Recovery hits: {ar.recovery_hits}
                  </div>
                </div>
                <StatusBadge label={ar.severity} />
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Rule Event History */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">
          Rule Event History ({events.length})
        </h2>
        {events.length === 0 ? (
          <div className="text-[12.5px] text-[#98a2b3] py-4">No rule events logged for the active replay.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                  <th className="py-2 pr-3">Case</th>
                  <th className="py-2 pr-3">Rule</th>
                  <th className="py-2 pr-3">Severity</th>
                  <th className="py-2 pr-3">First Hit</th>
                  <th className="py-2 pr-3">Confirm</th>
                  <th className="py-2 pr-3">End</th>
                  <th className="py-2 pr-3">Duration</th>
                  <th className="py-2 pr-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#202633] mono-num">
                {events.map((ev: any, idx: number) => (
                  <tr key={`${ev.rule}-${idx}`}>
                    <td className="py-2 pr-3 text-white">{ev.case_id}</td>
                    <td className="py-2 pr-3 text-slate-200">{ev.rule}</td>
                    <td className="py-2 pr-3"><StatusBadge label={ev.severity} /></td>
                    <td className="py-2 pr-3 text-slate-300">{String(ev.first_hit).slice(0, 16)}</td>
                    <td className="py-2 pr-3 text-slate-300">{String(ev.confirm).slice(0, 16)}</td>
                    <td className="py-2 pr-3 text-slate-300">{ev.end ? String(ev.end).slice(0, 16) : '--'}</td>
                    <td className="py-2 pr-3 text-slate-300">{ev.duration_minutes} min</td>
                    <td className="py-2 pr-3">
                      <StatusBadge label={ev.open ? 'OPEN' : 'RECOVERED'} />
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
