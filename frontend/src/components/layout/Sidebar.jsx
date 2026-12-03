import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutGrid,
  Clock,
  Thermometer,
  Activity,
  Wrench,
  Monitor,
  Play,
  Bell,
  Sun,
  ShieldCheck,
  X,
} from 'lucide-react';

const navItems = [
  { name: 'Dashboard', path: '/dashboard', icon: LayoutGrid },
  { name: 'Live Monitoring', path: '/live-monitoring', icon: Clock },
  { name: 'Thermal & Climate', path: '/thermal-stress', icon: Thermometer },
  { name: 'AI Anomaly', path: '/ai-anomaly-detection', icon: Activity },
  { name: 'Maintenance', path: '/predictive-maintenance', icon: Wrench },
  { name: 'Devices & Sensors', path: '/monitor', icon: Monitor },
  { name: 'Demo Conditions', path: '/simulation', icon: Play },
  { name: 'Alerts & Reports', path: '/alerts-reports', icon: Bell },
];

export default function Sidebar({ isOpen, onClose }) {
  return (
    <aside
      className={`
        fixed top-0 left-0 bottom-0 z-40 w-60 bg-[#0D0A10] border-r border-white/[0.06]
        flex flex-col justify-between transition-transform duration-300 md:translate-x-0
        ${isOpen ? 'translate-x-0' : '-translate-x-full'}
      `}
    >
      <div>
        {/* Brand Header */}
        <div className="flex items-center justify-between px-6 pt-7 pb-6">
          <NavLink to="/" onClick={onClose} className="flex items-center gap-2.5 group">
            <div className="w-7 h-7 rounded-lg bg-white/[0.06] border border-white/15 flex items-center justify-center text-white group-hover:border-[#C8A6DC]/50 transition-colors">
              <ShieldCheck className="w-4 h-4 stroke-[2]" />
            </div>
            <span className="text-[15px] font-semibold text-white tracking-tight">
              GridGuard AI
            </span>
          </NavLink>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-white md:hidden"
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="px-3.5 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onClose}
                className={({ isActive }) => `
                  flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[13px] transition-all duration-150
                  ${
                    isActive
                      ? 'gg-nav-active font-medium text-white'
                      : 'text-[#9B95A6] hover:text-white hover:bg-white/[0.03]'
                  }
                `}
              >
                <Icon className="w-4 h-4 stroke-[1.75] shrink-0" />
                <span className="truncate">{item.name}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Bottom Settings Link */}
      <div className="px-3.5 pb-6 pt-4">
        <NavLink
          to="/settings"
          onClick={onClose}
          className={({ isActive }) => `
            flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-[13px] transition-all duration-150
            ${
              isActive
                ? 'gg-nav-active font-medium text-white'
                : 'text-[#9B95A6] hover:text-white hover:bg-white/[0.03]'
            }
          `}
        >
          <Sun className="w-4 h-4 stroke-[1.75] shrink-0" />
          <span>Settings</span>
        </NavLink>
      </div>
    </aside>
  );
}
