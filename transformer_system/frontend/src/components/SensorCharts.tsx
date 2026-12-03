import React from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { Layer2ScoreRecord, ObservationRecord } from '../types/monitoring';

const formatTs = (ts: string) => {
  if (!ts) return '';
  return ts.replace('T', ' ').slice(5, 16);
};

const tooltipStyle = {
  backgroundColor: '#12161e',
  border: '1px solid #394357',
  borderRadius: '6px',
  fontSize: '12px',
  color: '#edf1f7',
};

export const SensorTimeSeriesCharts: React.FC<{
  observations: ObservationRecord[];
  scores: Layer2ScoreRecord[];
  threshold?: number;
}> = ({ observations, scores, threshold = 0.24316641199165895 }) => {
  const obsData = observations.map((o) => ({
    ts: formatTs(o.timestamp),
    ambient: o.ambient,
    tempDev: o.temperature_deviation,
    current: o.current,
    voltage: o.voltage,
  }));

  const aiData = scores.map((s) => ({
    ts: formatTs(s.window_end),
    reconstruction_error: Number(s.reconstruction_error.toFixed(6)),
    threshold: s.threshold,
    dominant: s.dominant_signal,
  }));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {/* 1. Ambient & Temperature Deviation */}
      <div className="eng-panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-[13.5px] font-medium text-white">
            Ambient Temperature & Temperature Deviation (°C)
          </h3>
          <span className="text-[11px] text-[#98a2b3] mono-num">
            {obsData.length} pts
          </span>
        </div>
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={obsData} margin={{ top: 6, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid stroke="#252c38" strokeDasharray="3 3" />
              <XAxis dataKey="ts" stroke="#98a2b3" fontSize={10.5} minTickGap={24} />
              <YAxis stroke="#98a2b3" fontSize={10.5} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <ReferenceLine y={36} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: 'Warn 36°C', fill: '#f59e0b', fontSize: 10 }} />
              <ReferenceLine y={40} stroke="#ef4444" strokeDasharray="4 4" label={{ value: 'Crit 40°C', fill: '#ef4444', fontSize: 10 }} />
              <Line type="monotone" dataKey="ambient" name="Ambient (°C)" stroke="#f59e0b" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              <Line type="monotone" dataKey="tempDev" name="Temp Deviation (°C)" stroke="#2dd4bf" strokeWidth={1.6} dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 2. Current */}
      <div className="eng-panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-[13.5px] font-medium text-white">Load Current (A)</h3>
          <span className="text-[11px] text-[#98a2b3] mono-num">
            Warn 145 A · Crit 175 A
          </span>
        </div>
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={obsData} margin={{ top: 6, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid stroke="#252c38" strokeDasharray="3 3" />
              <XAxis dataKey="ts" stroke="#98a2b3" fontSize={10.5} minTickGap={24} />
              <YAxis stroke="#98a2b3" fontSize={10.5} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <ReferenceLine y={145} stroke="#f59e0b" strokeDasharray="4 4" />
              <ReferenceLine y={175} stroke="#ef4444" strokeDasharray="4 4" />
              <Line type="monotone" dataKey="current" name="Current (A)" stroke="#60a5fa" strokeWidth={1.8} dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 3. Voltage */}
      <div className="eng-panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-[13.5px] font-medium text-white">Line Voltage (V)</h3>
          <span className="text-[11px] text-[#98a2b3] mono-num">
            Band 220–255 V
          </span>
        </div>
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={obsData} margin={{ top: 6, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid stroke="#252c38" strokeDasharray="3 3" />
              <XAxis dataKey="ts" stroke="#98a2b3" fontSize={10.5} minTickGap={24} />
              <YAxis stroke="#98a2b3" fontSize={10.5} domain={['auto', 'auto']} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <ReferenceLine y={220} stroke="#f97316" strokeDasharray="4 4" />
              <ReferenceLine y={255} stroke="#f97316" strokeDasharray="4 4" />
              <Line type="monotone" dataKey="voltage" name="Voltage (V)" stroke="#a78bfa" strokeWidth={1.8} dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 4. Layer 2 LSTM Autoencoder Reconstruction Error */}
      <div className="eng-panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-[13.5px] font-medium text-white">
            LSTM Autoencoder Reconstruction Error vs Frozen Threshold
          </h3>
          <span className="text-[11px] text-[#98a2b3] mono-num">
            Threshold {threshold.toFixed(4)}
          </span>
        </div>
        <div className="h-56">
          {aiData.length === 0 ? (
            <div className="h-full flex items-center justify-center text-[12.5px] text-amber-300 border border-dashed border-[#2d3646] rounded">
              {observations.length < 96
                ? `Collecting valid history: ${observations.length}/96 observations required for first AI window`
                : 'Awaiting first evaluated 96-step AI window...'}
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={aiData} margin={{ top: 6, right: 12, left: -8, bottom: 0 }}>
                <CartesianGrid stroke="#252c38" strokeDasharray="3 3" />
                <XAxis dataKey="ts" stroke="#98a2b3" fontSize={10.5} minTickGap={20} />
                <YAxis stroke="#98a2b3" fontSize={10.5} />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <ReferenceLine
                  y={threshold}
                  stroke="#ef4444"
                  strokeDasharray="4 4"
                  label={{ value: `Threshold ${threshold.toFixed(4)}`, fill: '#ef4444', fontSize: 10 }}
                />
                <Line
                  type="monotone"
                  dataKey="reconstruction_error"
                  name="Reconstruction Error (MSE)"
                  stroke="#2dd4bf"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </div>
  );
};
