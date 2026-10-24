import React from 'react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { ChartWrapper } from './ChartWrapper';

interface TriageOutcome {
  name: string;
  count: number;
  percentage: number;
}

interface GreyscaleDonutChartProps {
  data: TriageOutcome[];
  loading?: boolean;
  error?: Error | null;
}

const GREY_SHADES = ['#111315', '#374151', '#6B7280', '#9CA3AF', '#D1D5DB'];

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ payload: TriageOutcome }>;
}

const CustomTooltip: React.FC<CustomTooltipProps> = ({ active, payload }) => {
  if (active && payload && payload.length) {
    const item = payload[0].payload;
    return (
      <div className="bg-[#111315] text-white px-3 py-1.5 rounded-xl text-[11px] shadow-lg border border-neutral-800">
        <div className="font-medium text-neutral-300">{item.name}</div>
        <div className="font-mono text-[13px] text-white">
          {item.count} cases ({item.percentage}%)
        </div>
      </div>
    );
  }
  return null;
};

export const GreyscaleDonutChart: React.FC<GreyscaleDonutChartProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  const totalCases = data?.reduce((acc, curr) => acc + curr.count, 0) || 0;

  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={220}>
      <div className="grid grid-cols-1 sm:grid-cols-2 items-center gap-4">
        {/* Donut graphic */}
        <div className="h-[200px] relative flex items-center justify-center">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={80}
                paddingAngle={3}
                dataKey="count"
              >
                {data.map((_, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={GREY_SHADES[index % GREY_SHADES.length]}
                    stroke="#FFFFFF"
                    strokeWidth={2}
                  />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>

          {/* Center KPI in high contrast serif italic */}
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none text-center">
            <span className="font-serif italic text-[24px] font-normal leading-none text-[#111315]">
              {totalCases}
            </span>
            <span className="text-[10px] uppercase font-sans tracking-wider text-[#6B7280] mt-1">
              Triaged
            </span>
          </div>
        </div>

        {/* Legend list with percentage pills */}
        <div className="space-y-2 pr-2">
          {data.map((item, index) => (
            <div
              key={item.name}
              className="flex items-center justify-between text-[12px] group"
            >
              <div className="flex items-center gap-2 truncate">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: GREY_SHADES[index % GREY_SHADES.length] }}
                />
                <span className="text-neutral-800 truncate font-normal">
                  {item.name}
                </span>
              </div>
              <span className="font-mono text-[11px] text-neutral-500 font-medium shrink-0 ml-2">
                {item.percentage}%
              </span>
            </div>
          ))}
        </div>
      </div>
    </ChartWrapper>
  );
};
