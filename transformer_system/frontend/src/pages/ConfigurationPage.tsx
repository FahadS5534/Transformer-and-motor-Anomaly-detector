import React, { useEffect, useState } from 'react';
import { Lock, Save } from 'lucide-react';
import { api } from '../services/api';
import type { PlaybackSpeed, SystemConfigPayload } from '../types/monitoring';

export const ConfigurationPage: React.FC = () => {
  const [config, setConfig] = useState<SystemConfigPayload | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void api.getConfig().then(setConfig).catch((e) => setError(e.message));
  }, []);

  const handleSave = async () => {
    if (!config) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.updateConfig({
        layer1: config.layer1,
        layer3: config.layer3,
        replay: config.replay,
      });
      setConfig(updated);
      setNotice('Configuration saved. New thresholds will apply to subsequent replays.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save configuration');
    } finally {
      setSaving(false);
    }
  };

  if (!config) {
    return <div className="text-[13px] text-[#98a2b3]">Loading configuration...</div>;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">System Configuration</h1>
          <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
            Configure Layer 1 rule thresholds, Layer 3 combined event parameters, and replay preferences. Frozen AI artifacts remain strictly read-only.
          </p>
        </div>
        <button
          onClick={() => void handleSave()}
          disabled={saving}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-teal-500 text-slate-950 font-medium text-[12.5px] hover:bg-teal-400 cursor-pointer disabled:opacity-50"
        >
          <Save className="w-4 h-4" />
          {saving ? 'Saving...' : 'Save Configuration'}
        </button>
      </div>

      {notice && (
        <div className="p-3 rounded bg-emerald-500/15 border border-emerald-500/35 text-emerald-200 text-[12.5px]">
          {notice}
        </div>
      )}
      {error && (
        <div className="p-3 rounded bg-red-500/15 border border-red-500/35 text-red-200 text-[12.5px]">
          {error}
        </div>
      )}

      {/* Read-Only Frozen Model Notice */}
      <div className="eng-panel p-4 border-slate-600/50">
        <div className="flex items-center gap-2 text-[13.5px] font-medium text-white mb-2">
          <Lock className="w-4 h-4 text-amber-300" />
          Frozen LSTM Autoencoder (Read-Only)
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[12px] mono-num">
          <div>
            <span className="text-[#98a2b3] block font-sans">Architecture</span>
            {config.frozen_model.architecture}
          </div>
          <div>
            <span className="text-[#98a2b3] block font-sans">Input Shape</span>
            ({config.frozen_model.window_size}, {config.frozen_model.features.length})
          </div>
          <div>
            <span className="text-[#98a2b3] block font-sans">Original Threshold</span>
            {config.frozen_model.threshold}
          </div>
          <div>
            <span className="text-[#98a2b3] block font-sans">Features</span>
            {config.frozen_model.features.join(', ')}
          </div>
        </div>
      </div>

      {/* Layer 1 Rule Thresholds */}
      <div className="eng-panel p-4 space-y-3">
        <h2 className="text-[14px] font-medium text-white">Layer 1 Rule Thresholds & Timing</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {Object.entries(config.layer1).map(([ruleKey, rule]) => (
            <div key={ruleKey} className="eng-subpanel p-3 space-y-2.5 text-[12px]">
              <div className="flex items-center justify-between">
                <span className="font-medium text-white mono-num">{ruleKey}</span>
                <label className="inline-flex items-center gap-1.5 text-[11px] text-slate-300">
                  <input
                    type="checkbox"
                    checked={rule.enabled}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        layer1: {
                          ...config.layer1,
                          [ruleKey]: { ...rule, enabled: e.target.checked },
                        },
                      })
                    }
                  />
                  Enabled
                </label>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[11px] text-[#98a2b3]">ON Threshold</label>
                  <input
                    type="number"
                    step="0.5"
                    value={rule.on_threshold}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        layer1: {
                          ...config.layer1,
                          [ruleKey]: { ...rule, on_threshold: Number(e.target.value) },
                        },
                      })
                    }
                    className="w-full px-2 py-1 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
                  />
                </div>
                <div>
                  <label className="text-[11px] text-[#98a2b3]">OFF Threshold</label>
                  <input
                    type="number"
                    step="0.5"
                    value={rule.off_threshold}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        layer1: {
                          ...config.layer1,
                          [ruleKey]: { ...rule, off_threshold: Number(e.target.value) },
                        },
                      })
                    }
                    className="w-full px-2 py-1 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
                  />
                </div>
                <div>
                  <label className="text-[11px] text-[#98a2b3]">Persistence (steps)</label>
                  <input
                    type="number"
                    min="1"
                    max="20"
                    value={rule.persistence_steps}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        layer1: {
                          ...config.layer1,
                          [ruleKey]: { ...rule, persistence_steps: Number(e.target.value) },
                        },
                      })
                    }
                    className="w-full px-2 py-1 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
                  />
                </div>
                <div>
                  <label className="text-[11px] text-[#98a2b3]">Recovery (steps)</label>
                  <input
                    type="number"
                    min="1"
                    max="20"
                    value={rule.recovery_steps}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        layer1: {
                          ...config.layer1,
                          [ruleKey]: { ...rule, recovery_steps: Number(e.target.value) },
                        },
                      })
                    }
                    className="w-full px-2 py-1 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Layer 3 & Replay Preferences */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="eng-panel p-4 space-y-3">
          <h2 className="text-[14px] font-medium text-white">Layer 3 Combined Alert Settings</h2>
          <div className="grid grid-cols-2 gap-3 text-[12px]">
            <div>
              <label className="text-[11px] text-[#98a2b3]">Layer 3 tau_on</label>
              <input
                type="number"
                step="0.005"
                value={config.layer3.tau_on}
                onChange={(e) =>
                  setConfig({ ...config, layer3: { ...config.layer3, tau_on: Number(e.target.value) } })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#98a2b3]">Layer 3 tau_off</label>
              <input
                type="number"
                step="0.005"
                value={config.layer3.tau_off}
                onChange={(e) =>
                  setConfig({ ...config, layer3: { ...config.layer3, tau_off: Number(e.target.value) } })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#98a2b3]">n_enter (steps)</label>
              <input
                type="number"
                min="1"
                max="20"
                value={config.layer3.n_enter}
                onChange={(e) =>
                  setConfig({ ...config, layer3: { ...config.layer3, n_enter: Number(e.target.value) } })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#98a2b3]">n_exit (steps)</label>
              <input
                type="number"
                min="1"
                max="20"
                value={config.layer3.n_exit}
                onChange={(e) =>
                  setConfig({ ...config, layer3: { ...config.layer3, n_exit: Number(e.target.value) } })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#98a2b3]">min_hold_steps</label>
              <input
                type="number"
                min="1"
                max="20"
                value={config.layer3.min_hold_steps}
                onChange={(e) =>
                  setConfig({ ...config, layer3: { ...config.layer3, min_hold_steps: Number(e.target.value) } })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
            <div>
              <label className="text-[11px] text-[#98a2b3]">merge_gap_steps</label>
              <input
                type="number"
                min="0"
                max="20"
                value={config.layer3.merge_gap_steps}
                onChange={(e) =>
                  setConfig({ ...config, layer3: { ...config.layer3, merge_gap_steps: Number(e.target.value) } })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
          </div>
        </div>

        <div className="eng-panel p-4 space-y-3">
          <h2 className="text-[14px] font-medium text-white">Replay Preferences</h2>
          <div className="grid grid-cols-2 gap-3 text-[12px]">
            <div>
              <label className="text-[11px] text-[#98a2b3]">Default Speed</label>
              <select
                value={config.replay.default_speed}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    replay: { ...config.replay, default_speed: e.target.value as PlaybackSpeed },
                  })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white"
              >
                {['1x', '2x', '5x', '10x', 'Fast'].map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-[11px] text-[#98a2b3]">Base 1x Delay (seconds)</label>
              <input
                type="number"
                step="0.05"
                min="0.05"
                max="5.0"
                value={config.replay.base_interval_seconds}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    replay: { ...config.replay, base_interval_seconds: Number(e.target.value) },
                  })
                }
                className="w-full px-2.5 py-1.5 rounded bg-[#0e1116] border border-[#2d3646] text-white mono-num"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
