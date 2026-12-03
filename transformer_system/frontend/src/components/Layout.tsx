import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Bell,
  Cpu,
  Database,
  FileBarChart2,
  FlaskConical,
  Gauge,
  HeartPulse,
  History,
  LayoutDashboard,
  Menu,
  PlayCircle,
  Radio,
  Router,
  Settings,
  ShieldAlert,
  Sliders,
  X,
} from 'lucide-react';
import { useReplay } from '../context/ReplayContext';
import { useMotor } from '../context/MotorContext';
import { StatusBadge } from './StatusBadge';

const NAV_GROUPS = [
  {
    title: 'Overview',
    items: [{ to: '/', label: 'Unified Overview', icon: LayoutDashboard }],
  },
  {
    title: 'Transformer Monitoring',
    items: [
      { to: '/monitoring', label: 'Live Monitoring', icon: Activity },
      { to: '/laboratory', label: 'Scenario Laboratory', icon: FlaskConical },
      { to: '/custom-simulation', label: 'Custom Simulation', icon: Sliders },
      { to: '/ai-anomaly', label: 'AI Anomaly Detection', icon: Cpu },
      { to: '/rules', label: 'Rule-Based Monitoring', icon: ShieldAlert },
      { to: '/combined-alerts', label: 'Combined Alerts', icon: AlertTriangle },
      { to: '/reports', label: 'Reports & Evaluation', icon: FileBarChart2 },
      { to: '/configuration', label: 'Configuration', icon: Settings },
    ],
  },
  {
    title: 'Motor Monitoring',
    items: [
      { to: '/motor', label: 'Motor Dashboard', icon: Gauge },
      { to: '/motor/live', label: 'Live Monitoring', icon: Activity },
      { to: '/motor/health', label: 'Motor Health', icon: HeartPulse },
      { to: '/motor/rules', label: 'Rule Monitoring', icon: ShieldAlert },
      { to: '/motor/alerts', label: 'Alerts', icon: Bell },
      { to: '/motor/simulation', label: 'Simulation Lab', icon: FlaskConical },
      { to: '/motor/replay', label: 'Replay & CSV', icon: PlayCircle },
      { to: '/motor/history', label: 'History & Baselines', icon: History },
    ],
  },
  {
    title: 'System',
    items: [{ to: '/system/devices', label: 'Device Management', icon: Router }],
  },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { replay, wsConnected, actionError, clearError } = useReplay();
  const { source: motorSource, overview: motorOv, wsConnected: motorWs } = useMotor();

  return (
    <div className="min-h-screen flex bg-[#0e1116] text-[#edf1f7]">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-[#12161e] border-r border-[#262d3b] flex flex-col justify-between transition-transform md:translate-x-0 overflow-y-auto ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div>
          <div className="px-5 py-4 border-b border-[#262d3b] flex items-center justify-between">
            <div>
              <div className="text-[14px] font-semibold tracking-tight text-white">
                GridGuard AI Console
              </div>
              <div className="text-[11px] text-[#98a2b3] mt-0.5">
                Transformer &amp; Motor Monitoring
              </div>
            </div>
            <button
              onClick={() => setMobileOpen(false)}
              className="md:hidden p-1 text-slate-400 hover:text-white"
              aria-label="Close navigation"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <nav className="p-3 space-y-4">
            {NAV_GROUPS.map((group) => (
              <div key={group.title}>
                <div className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                  {group.title}
                </div>
                <div className="space-y-0.5">
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        end={item.to === '/' || item.to === '/motor'}
                        onClick={() => setMobileOpen(false)}
                        className={({ isActive }) =>
                          `flex items-center gap-2.5 px-3 py-1.5 rounded-md text-[12.5px] transition-colors ${
                            isActive
                              ? 'bg-[#1e2633] text-teal-300 border border-teal-500/30 font-medium'
                              : 'text-[#98a2b3] hover:text-white hover:bg-[#191f2a]'
                          }`
                        }
                      >
                        <Icon className="w-3.5 h-3.5 shrink-0" />
                        <span className="truncate">{item.label}</span>
                      </NavLink>
                    );
                  })}
                </div>
              </div>
            ))}
          </nav>
        </div>

        <div className="p-4 border-t border-[#262d3b] space-y-1.5 text-[11px] text-[#98a2b3]">
          <div className="flex items-center justify-between">
            <span>Transformer WS</span>
            <span className={wsConnected ? 'text-emerald-400' : 'text-amber-400'}>
              {wsConnected ? 'Connected' : 'Reconnecting'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span>Motor WS ({motorSource})</span>
            <span className={motorWs ? 'text-emerald-400' : 'text-amber-400'}>
              {motorWs ? 'Connected' : 'Polling'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span>TX Replay</span>
            <span className="mono-num text-slate-200">{replay.status.toUpperCase()}</span>
          </div>
          <div className="text-[10px] text-slate-500 pt-1 border-t border-[#262d3b] flex items-center gap-1">
            <Database className="w-3 h-3" />
            <span>Frozen LSTM AE · 96×3 · 0.2432</span>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 md:pl-64 flex flex-col min-w-0">
        {/* Global status bar */}
        <header className="sticky top-0 z-30 bg-[#12161e]/95 backdrop-blur border-b border-[#262d3b] px-4 sm:px-6 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="md:hidden p-1.5 rounded border border-[#2d3646] text-slate-300"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="flex items-center gap-2 text-[12px]">
              <Radio
                className={`w-3.5 h-3.5 ${
                  replay.status === 'running' ? 'text-emerald-400 animate-pulse' : 'text-slate-500'
                }`}
              />
              <span className="text-[#98a2b3]">TX:</span>
              <span className="font-medium text-white">
                {replay.case_id ? `${replay.case_id}` : 'Idle'}
              </span>
              {replay.case_id && <StatusBadge label={replay.data_label} />}
              <span className="text-[#2d3646]">|</span>
              <span className="text-[#98a2b3]">Motor:</span>
              <StatusBadge label={motorOv?.effective_status || (motorSource === 'LIVE' ? 'OFFLINE' : motorSource)} />
              <StatusBadge label={motorOv?.motor_state || 'OFF'} />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-[12px]">
            <div className="flex items-center gap-1.5">
              <span className="text-[#98a2b3]">TX Step:</span>
              <span className="mono-num text-white">
                {replay.processed_observations}/{replay.total_observations}
              </span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="text-[#98a2b3]">AI Window:</span>
              <span
                className={`mono-num ${
                  replay.model_ready ? 'text-emerald-300' : 'text-amber-300'
                }`}
              >
                {replay.ai_readiness_message}
              </span>
            </div>
          </div>
        </header>

        {actionError && (
          <div className="mx-4 sm:mx-6 mt-4 px-4 py-2.5 rounded bg-red-500/15 border border-red-500/35 text-red-200 text-[12.5px] flex items-center justify-between">
            <span>{actionError}</span>
            <button onClick={clearError} className="text-xs underline ml-4 cursor-pointer">
              Dismiss
            </button>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
