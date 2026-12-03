import React from 'react';

const STYLES: Record<string, string> = {
  NORMAL: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  LOW: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  OK: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  HEALTHY: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  GOOD: 'bg-teal-500/15 text-teal-300 border-teal-500/35',
  LIVE: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  ONLINE: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  RUNNING: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  WARNING: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  DEGRADED: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  STARTING: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  COOLING: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  HIGH: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
  POOR: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
  CRITICAL: 'bg-red-500/15 text-red-300 border-red-500/35',
  TRIGGERED: 'bg-red-500/15 text-red-300 border-red-500/35',
  ANOMALY: 'bg-red-500/15 text-red-300 border-red-500/35',
  SENSOR_ERROR: 'bg-red-500/15 text-red-300 border-red-500/35',
  PROTECTIVE_TRIP: 'bg-red-500/20 text-red-200 border-red-500/50',
  OFFLINE: 'bg-slate-700/60 text-slate-300 border-slate-500/40',
  OFF: 'bg-slate-700/60 text-slate-300 border-slate-500/40',
  SKIPPED: 'bg-slate-700/50 text-slate-300 border-slate-600/40',
  UNAVAILABLE: 'bg-slate-700/50 text-slate-400 border-slate-600/40',
  RULE_BASED: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  AI_BASED: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  COMBINED: 'bg-red-500/15 text-red-300 border-red-500/35',
  SIMULATED: 'bg-slate-700/60 text-slate-200 border-slate-500/40',
  SIMULATION: 'bg-amber-500/15 text-amber-200 border-amber-500/35',
  DUMMY: 'bg-amber-500/15 text-amber-200 border-amber-500/35',
  RECORDED: 'bg-blue-500/15 text-blue-300 border-blue-500/35',
  REPLAY: 'bg-purple-500/15 text-purple-300 border-purple-500/35',
  HISTORICAL_REPLAY: 'bg-teal-500/15 text-teal-300 border-teal-500/35',
  REPLAY_DATA: 'bg-teal-500/15 text-teal-300 border-teal-500/35',
};

export const StatusBadge: React.FC<{ label: string; className?: string }> = ({
  label,
  className = '',
}) => {
  const key = label.toUpperCase();
  const tone =
    STYLES[key] || 'bg-slate-700/50 text-slate-300 border-slate-600/40';
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium border tracking-wide ${tone} ${className}`}
    >
      {label}
    </span>
  );
};
