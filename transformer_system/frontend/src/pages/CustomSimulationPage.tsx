import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Play, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { useReplay } from '../context/ReplayContext';
import type { ScenarioMeta } from '../types/monitoring';
import { StatusBadge } from '../components/StatusBadge';

const PROFILES = [
  { value: 'normal', label: 'Normal Operation' },
  { value: 'mild_temperature_rise', label: 'Mild Temperature Rise' },
  { value: 'high_temperature', label: 'High Temperature' },
  { value: 'current_overload', label: 'Current Overload' },
  { value: 'voltage_abnormality', label: 'Voltage Abnormality' },
  { value: 'combined_abnormality', label: 'Combined Abnormality' },
  { value: 'custom_variation', label: 'Custom Variation' },
];

export const CustomSimulationPage: React.FC = () => {
  const navigate = useNavigate();
  const { refreshScenarios, startReplay } = useReplay();

  const [form, setForm] = useState({
    name: '',
    starting_ambient: 28.0,
    starting_current: 85.0,
    starting_voltage: 240.0,
    profile: 'high_temperature',
    duration_hours: 48,
    ambient_delta: 12.0,
    current_delta: 60.0,
    voltage_delta: -25.0,
    seed: 42,
  });

  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [generated, setGenerated] = useState<{
    scenario: ScenarioMeta;
    observations: Record<string, any>[];
  } | null>(null);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    try {
      const res = await api.generateCustomSimulation(form);
      setGenerated(res);
      await refreshScenarios();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Generation failed');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Custom Simulation Generator</h1>
        <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
          Generate a complete 15-minute chronological sensor dataset (minimum 96 valid steps) from starting conditions. All generated series are labelled <span className="text-white font-medium">SIMULATED</span> and run through the exact Layer 1, Layer 2, and Layer 3 pipeline.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <form onSubmit={handleGenerate} className="lg:col-span-5 eng-panel p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-[14px] font-medium text-white">Generation Parameters</h2>
            <StatusBadge label="SIMULATED" />
          </div>

          <div>
            <label className="block text-[12px] text-[#98a2b3] mb-1">Scenario Name (optional)</label>
            <input
              type="text"
              placeholder="e.g. Substation Thermal Excursion Test"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full px-3 py-2 rounded bg-[#0e1116] border border-[#2d3646] text-[13px] text-white"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-[11.5px] text-[#98a2b3] mb-1">Start Ambient (°C)</label>
              <input
                type="number"
                step="0.5"
                min="-5"
                max="65"
                value={form.starting_ambient}
                onChange={(e) => setForm({ ...form, starting_ambient: Number(e.target.value) })}
                className="w-full px-2.5 py-2 rounded bg-[#0e1116] border border-[#2d3646] text-[13px] text-white mono-num"
              />
            </div>
            <div>
              <label className="block text-[11.5px] text-[#98a2b3] mb-1">Start Current (A)</label>
              <input
                type="number"
                step="1"
                min="0"
                max="350"
                value={form.starting_current}
                onChange={(e) => setForm({ ...form, starting_current: Number(e.target.value) })}
                className="w-full px-2.5 py-2 rounded bg-[#0e1116] border border-[#2d3646] text-[13px] text-white mono-num"
              />
            </div>
            <div>
              <label className="block text-[11.5px] text-[#98a2b3] mb-1">Start Voltage (V)</label>
              <input
                type="number"
                step="0.5"
                min="120"
                max="300"
                value={form.starting_voltage}
                onChange={(e) => setForm({ ...form, starting_voltage: Number(e.target.value) })}
                className="w-full px-2.5 py-2 rounded bg-[#0e1116] border border-[#2d3646] text-[13px] text-white mono-num"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11.5px] text-[#98a2b3] mb-1">Scenario Profile</label>
              <select
                value={form.profile}
                onChange={(e) => setForm({ ...form, profile: e.target.value })}
                className="w-full px-2.5 py-2 rounded bg-[#0e1116] border border-[#2d3646] text-[13px] text-white"
              >
                {PROFILES.map((p) => (
                  <option key={p.value} value={p.value}>{p.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11.5px] text-[#98a2b3] mb-1">Duration (24–168 h)</label>
              <input
                type="number"
                min="24"
                max="168"
                step="6"
                value={form.duration_hours}
                onChange={(e) => setForm({ ...form, duration_hours: Number(e.target.value) })}
                className="w-full px-2.5 py-2 rounded bg-[#0e1116] border border-[#2d3646] text-[13px] text-white mono-num"
              />
            </div>
          </div>

          {form.profile === 'custom_variation' && (
            <div className="grid grid-cols-3 gap-3 pt-1 border-t border-[#262d3b]">
              <div>
                <label className="block text-[11px] text-[#98a2b3] mb-1">Ambient Δ (°C)</label>
                <input
                  type="number"
                  step="0.5"
                  value={form.ambient_delta}
                  onChange={(e) => setForm({ ...form, ambient_delta: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-[12.5px] text-white mono-num"
                />
              </div>
              <div>
                <label className="block text-[11px] text-[#98a2b3] mb-1">Current Δ (A)</label>
                <input
                  type="number"
                  step="1"
                  value={form.current_delta}
                  onChange={(e) => setForm({ ...form, current_delta: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-[12.5px] text-white mono-num"
                />
              </div>
              <div>
                <label className="block text-[11px] text-[#98a2b3] mb-1">Voltage Δ (V)</label>
                <input
                  type="number"
                  step="1"
                  value={form.voltage_delta}
                  onChange={(e) => setForm({ ...form, voltage_delta: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-[12.5px] text-white mono-num"
                />
              </div>
            </div>
          )}

          {error && (
            <div className="p-2.5 rounded bg-red-500/15 border border-red-500/35 text-red-200 text-[12px]">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={generating}
            className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded bg-teal-500 text-slate-950 font-medium text-[13px] hover:bg-teal-400 disabled:opacity-50 cursor-pointer"
          >
            <Sparkles className="w-4 h-4" />
            {generating ? 'Generating Time Series...' : 'Generate Simulation'}
          </button>
        </form>

        {/* Generated Preview */}
        <div className="lg:col-span-7 eng-panel p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[14px] font-medium text-white">Generated Scenario Output</h2>
            {generated && (
              <button
                onClick={() => {
                  void startReplay(generated.scenario.case_id, '5x');
                  navigate('/laboratory');
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-teal-500 text-slate-950 font-medium text-[12.5px] hover:bg-teal-400 cursor-pointer"
              >
                <Play className="w-3.5 h-3.5" />
                Replay Generated Scenario
              </button>
            )}
          </div>

          {!generated ? (
            <div className="h-64 flex items-center justify-center text-[12.5px] text-[#98a2b3] border border-dashed border-[#2b3342] rounded">
              Configure starting conditions and click "Generate Simulation" to build a validated 15-minute CSV series.
            </div>
          ) : (
            <div className="space-y-3">
              <div className="eng-subpanel p-3 flex flex-wrap items-center justify-between gap-2 text-[12px]">
                <div>
                  <span className="mono-num text-teal-300 font-medium">{generated.scenario.case_id}</span>
                  <span className="text-white ml-2">{generated.scenario.name}</span>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge label="SIMULATED" />
                  <span className="mono-num text-slate-300">
                    {generated.scenario.observation_count} rows · {generated.scenario.valid_windows} windows
                  </span>
                </div>
              </div>

              <div className="max-h-72 overflow-y-auto">
                <table className="w-full text-left text-[12px]">
                  <thead>
                    <tr className="border-b border-[#262d3b] text-[#98a2b3]">
                      <th className="py-1.5 pr-3">Timestamp</th>
                      <th className="py-1.5 pr-3">Ambient (°C)</th>
                      <th className="py-1.5 pr-3">Current (A)</th>
                      <th className="py-1.5 pr-3">Voltage (V)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#202633] mono-num">
                    {generated.observations.slice(0, 48).map((row, idx) => (
                      <tr key={idx}>
                        <td className="py-1.5 pr-3 text-slate-300">{row.timestamp}</td>
                        <td className="py-1.5 pr-3 text-amber-300">{row.ambient}</td>
                        <td className="py-1.5 pr-3 text-blue-300">{row.current}</td>
                        <td className="py-1.5 pr-3 text-purple-300">{row.voltage}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="text-[11px] text-[#98a2b3]">
                Showing first 48 of {generated.observations.length} generated observations. Actual detection results are computed during replay without pre-judging outcomes.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
