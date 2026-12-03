import React from 'react';

const STYLES: Record<string, string> = {
  NORMAL: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  LOW: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  WARNING: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  HIGH: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
  CRITICAL: 'bg-red-500/15 text-red-300 border-red-500/35',
  ANOMALY: 'bg-red-500/15 text-red-300 border-red-500/35',
  RULE_BASED: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  AI_BASED: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  COMBINED: 'bg-red-500/15 text-red-300 border-red-500/35',
  SIMULATED: 'bg-slate-700/60 text-slate-200 border-slate-500/40',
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
