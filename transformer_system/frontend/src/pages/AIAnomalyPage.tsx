import React, { useEffect, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import { useReplay } from '../context/ReplayContext';
import { StatusBadge } from '../components/StatusBadge';

export const AIAnomalyPage: React.FC = () => {
  const { replay, layer2Scores } = useReplay();
  const [layer2Info, setLayer2Info] = useState<Record<string, any> | null>(null);

  useEffect(() => {
    void api.getLayer2Anomaly().then(setLayer2Info).catch(() => null);
  }, [replay.status]);

  const l2 = replay.latest_layer2;
  const threshold = l2?.threshold ?? layer2Info?.frozen_threshold ?? 0.24316641199165895;
  const ready = Boolean(replay.model_ready && l2?.model_ready);

  const chartData = layer2Scores.map((s) => ({
    ts: s.window_end.replace('T', ' ').slice(5, 16),
    err: Number(s.reconstruction_error.toFixed(6)),
    tErr: Number(s.temperature_error.toFixed(4)),
    cErr: Number(s.current_error.toFixed(4)),
    vErr: Number(s.voltage_error.toFixed(4)),
  }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">AI Anomaly Detection (Layer 2)</h1>
          <p className="text-[12.5px] text-[#98a2b3] mt-0.5">
            Frozen LSTM Autoencoder (96 × 3) inference using seasonal temperature deviation, current, and voltage.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge label={layer2Info?.model_loaded ? 'MODEL LOADED' : 'CHECKING'} />
          {ready ? (
            <StatusBadge label={l2?.is_anomaly ? 'ANOMALY' : 'NORMAL'} />
          ) : (
            <StatusBadge label="INSUFFICIENT HISTORY" />
          )}
        </div>
      </div>

      {/* Top Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Sequence Readiness</div>
          <div className={`text-[16px] font-semibold mono-num mt-1 ${ready ? 'text-emerald-300' : 'text-amber-300'}`}>
            {replay.ai_readiness_message}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            {ready ? `${l2?.window_start?.slice(0, 16)} → ${l2?.window_end?.slice(0, 16)}` : 'No result before 96 contiguous steps'}
          </div>
        </div>

        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Actual Reconstruction Error</div>
          <div className="text-2xl font-semibold text-white mono-num mt-1">
            {ready && l2?.reconstruction_error != null ? l2.reconstruction_error.toFixed(6) : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Frozen threshold: <span className="mono-num text-slate-200">{threshold.toFixed(6)}</span>
          </div>
        </div>

        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Normal / Anomaly Decision</div>
          <div className="text-2xl font-semibold mt-1">
            {ready ? (
              <span className={l2?.is_anomaly ? 'text-red-400' : 'text-emerald-400'}>
                {l2?.is_anomaly ? 'ANOMALY' : 'NORMAL'}
              </span>
            ) : (
              <span className="text-amber-300 text-base">Pending 96/96</span>
            )}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            {ready && l2?.threshold_ratio != null ? `${l2.threshold_ratio.toFixed(2)}× threshold` : 'Actual model output only'}
          </div>
        </div>

        <div className="eng-panel p-4">
          <div className="text-[11.5px] text-[#98a2b3]">Dominant Reconstruction Signal</div>
          <div className="text-lg font-semibold text-teal-300 mono-num mt-1">
            {ready && l2?.dominant_signal ? l2.dominant_signal : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            {ready && l2?.temperature_error != null
              ? `T:${l2.temperature_error.toFixed(3)} · I:${l2.current_error?.toFixed(3)} · V:${l2.voltage_error?.toFixed(3)}`
              : 'Derived from per-feature MSE'}
          </div>
        </div>
      </div>

      {/* Historical Reconstruction Timeline */}
      <div className="eng-panel p-4">
        <h2 className="text-[14px] font-medium text-white mb-3">
          Reconstruction Error Timeline vs Frozen Threshold ({threshold.toFixed(4)})
        </h2>
        <div className="h-64">
          {chartData.length === 0 ? (
            <div className="h-full flex items-center justify-center text-[12.5px] text-amber-300 border border-dashed border-[#2b3342] rounded">
              {replay.ai_readiness_message} — AI inference starts once 96 valid 15-minute observations accumulate.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 8, right: 16, left: -8, bottom: 0 }}>
                <CartesianGrid stroke="#252c38" strokeDasharray="3 3" />
                <XAxis dataKey="ts" stroke="#98a2b3" fontSize={10.5} minTickGap={24} />
                <YAxis stroke="#98a2b3" fontSize={10.5} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#12161e',
                    border: '1px solid #394357',
                    borderRadius: '6px',
                    fontSize: '12px',
                  }}
                />
                <ReferenceLine y={threshold} stroke="#ef4444" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="err" name="Reconstruction Error" stroke="#2dd4bf" strokeWidth={2} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Explanation & Model Specs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="eng-panel p-4 space-y-2">
          <h3 className="text-[14px] font-medium text-white">Interpretation of Model Output</h3>
          <p className="text-[12.5px] text-[#98a2b3] leading-relaxed">
            {!ready
              ? 'The frozen LSTM Autoencoder requires 96 contiguous 15-minute readings (24 hours) with zero timestamp gaps before computing reconstruction error.'
              : l2?.is_anomaly
              ? `The 24-hour sequence reconstruction error (${l2.reconstruction_error?.toFixed(4)}) exceeds the frozen 95th-percentile baseline threshold (${threshold.toFixed(4)}). The largest MSE contribution came from '${l2.dominant_signal}'. Note: high reconstruction error indicates deviation from learned normal sequences, not a confirmed physical failure.`
              : `The 24-hour sequence reconstruction error (${l2?.reconstruction_error?.toFixed(4)}) remains below the frozen threshold (${threshold.toFixed(4)}), indicating normal multivariate trajectory relative to training data.`}
          </p>
        </div>

        <div className="eng-panel p-4">
          <h3 className="text-[14px] font-medium text-white mb-2">Frozen Model Specification</h3>
          <div className="grid grid-cols-2 gap-2 text-[12px]">
            <div className="text-[#98a2b3]">Architecture</div>
            <div className="text-white mono-num">LSTM Autoencoder</div>
            <div className="text-[#98a2b3]">Input Shape</div>
            <div className="text-white mono-num">(96, 3) · 24h @ 15m</div>
            <div className="text-[#98a2b3]">Features (exact order)</div>
            <div className="text-white mono-num">temp_dev, current, voltage</div>
            <div className="text-[#98a2b3]">Runtime Backend</div>
            <div className="text-white mono-num">{layer2Info?.runtime_backend || 'keras_archive_numpy'}</div>
          </div>
        </div>
      </div>
    </div>
  );
};
