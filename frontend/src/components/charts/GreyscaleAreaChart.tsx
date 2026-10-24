import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts';
import { ChartWrapper } from './ChartWrapper';

interface HourlyData {
  hour: string;
  voice: number;
  whatsapp: number;
  web: number;
  app: number;
}

interface GreyscaleAreaChartProps {
  data: HourlyData[];
  loading?: boolean;
  error?: Error | null;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ name: string; value: number; fill: string; color: string }>;
  label?: string;
}

const CustomTooltip: React.FC<CustomTooltipProps> = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    const total = payload.reduce((acc, curr) => acc + (curr.value || 0), 0);
    return (
      <div className="bg-[#111315] text-white px-3 py-2 rounded-xl text-[11px] shadow-lg border border-neutral-800 space-y-1">
        <div className="font-semibold text-neutral-300 pb-1 border-b border-neutral-800 flex justify-between gap-4">
          <span>{label}</span>
          <span className="text-white font-mono">{total} total</span>
        </div>
        {payload.map((entry) => (
          <div key={entry.name} className="flex items-center justify-between gap-3 text-neutral-300">
            <span className="capitalize">{entry.name}:</span>
            <span className="font-mono text-white">{entry.value}</span>
          </div>
        ))}
      </div>
    );
  }
  return null;
};

export const GreyscaleAreaChart: React.FC<GreyscaleAreaChartProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={220}>
      <div className="h-[220px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={data}
            margin={{ top: 10, right: 10, left: -24, bottom: 0 }}
          >
            <defs>
              {/* Greyscale gradients without color */}
              <linearGradient id="fillVoice" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#111315" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#111315" stopOpacity={0.1} />
              </linearGradient>
              <linearGradient id="fillWhatsapp" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#4B5563" stopOpacity={0.7} />
                <stop offset="95%" stopColor="#4B5563" stopOpacity={0.08} />
              </linearGradient>
              <linearGradient id="fillWeb" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#9CA3AF" stopOpacity={0.6} />
                <stop offset="95%" stopColor="#9CA3AF" stopOpacity={0.05} />
              </linearGradient>
              <linearGradient id="fillApp" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#D1D5DB" stopOpacity={0.5} />
                <stop offset="95%" stopColor="#D1D5DB" stopOpacity={0.02} />
              </linearGradient>
            </defs>

            <CartesianGrid
              strokeDasharray="2 4"
              vertical={false}
              stroke="#E5E7EB"
            />
            <XAxis
              dataKey="hour"
              stroke="#9CA3AF"
              fontSize={11}
              tickLine={false}
              axisLine={false}
              dy={8}
            />
            <YAxis
              stroke="#9CA3AF"
              fontSize={11}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} />

            <Area
              type="monotone"
              dataKey="voice"
              stackId="1"
              stroke="#111315"
              strokeWidth={1.75}
              fill="url(#fillVoice)"
              name="voice"
            />
            <Area
              type="monotone"
              dataKey="whatsapp"
              stackId="1"
              stroke="#4B5563"
              strokeWidth={1.5}
              strokeDasharray="4 2"
              fill="url(#fillWhatsapp)"
              name="whatsapp"
            />
            <Area
              type="monotone"
              dataKey="web"
              stackId="1"
              stroke="#6B7280"
              strokeWidth={1.25}
              fill="url(#fillWeb)"
              name="web"
            />
            <Area
              type="monotone"
              dataKey="app"
              stackId="1"
              stroke="#9CA3AF"
              strokeWidth={1}
              strokeDasharray="2 2"
              fill="url(#fillApp)"
              name="app"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Greyscale Legend */}
      <div className="flex items-center justify-center gap-5 mt-3 text-[11px] text-[#6B7280]">
        <div className="flex items-center gap-1.5">
          <span className="w-3 h-1.5 bg-[#111315] rounded-full inline-block" />
          <span>Voice (evening spike)</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-3 h-1.5 bg-[#4B5563] rounded-full inline-block" />
          <span>WhatsApp</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-3 h-1.5 bg-[#6B7280] rounded-full inline-block" />
          <span>Web</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-3 h-1.5 bg-[#9CA3AF] rounded-full inline-block" />
          <span>App</span>
        </div>
      </div>
    </ChartWrapper>
  );
};
