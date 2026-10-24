import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Cell,
} from 'recharts';
import { ChartWrapper } from './ChartWrapper';
import { useThemeStore } from '@/stores/themeStore';

export interface DayVisitItem {
  day: string;
  visits: number;
  completed: number;
}

interface VisitsBarChartProps {
  data: DayVisitItem[];
  loading?: boolean;
  error?: Error | null;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ payload: DayVisitItem }>;
  label?: string;
}

const CustomTooltip: React.FC<CustomTooltipProps> = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    const item = payload[0].payload;
    return (
      <div className="bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] px-3 py-1.5 rounded-xl text-[11px] shadow-lg border border-neutral-800 dark:border-neutral-200">
        <span className="font-semibold">{label}</span>
        <div className="font-mono text-[12px] mt-0.5">
          {item.visits} visits ({item.completed} completed)
        </div>
      </div>
    );
  }
  return null;
};

export const VisitsBarChart: React.FC<VisitsBarChartProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  const { theme } = useThemeStore();
  const isDark = theme === 'dark';

  const gridColor = isDark ? '#38393E' : '#E5E7EB';
  const tickColor = isDark ? '#A0A3AB' : '#6B7280';
  const barColor = isDark ? '#ECECEC' : '#111315';
  const activeBarColor = isDark ? '#FFFFFF' : '#000000';

  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={200}>
      <div className="h-[200px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            margin={{ top: 10, right: 10, left: -24, bottom: 0 }}
          >
            <CartesianGrid
              strokeDasharray="2 4"
              vertical={false}
              stroke={gridColor}
            />
            <XAxis
              dataKey="day"
              stroke={tickColor}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              dy={6}
            />
            <YAxis
              stroke={tickColor}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              allowDecimals={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="visits" radius={[8, 8, 0, 0]} maxBarSize={32}>
              {data.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={index === data.length - 2 ? activeBarColor : barColor}
                  className="transition-opacity duration-200 hover:opacity-85"
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="flex items-center justify-between text-[11px] text-[#6B7280] dark:text-[#A0A3AB] pt-2 px-1">
        <span>Total this week: 28 visits</span>
        <span>Avg: 4.0 / day</span>
      </div>
    </ChartWrapper>
  );
};
