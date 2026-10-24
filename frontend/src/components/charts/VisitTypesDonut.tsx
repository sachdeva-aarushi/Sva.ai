import React from 'react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { ChartWrapper } from './ChartWrapper';
import { useThemeStore } from '@/stores/themeStore';

export interface VisitTypeItem {
  name: string;
  count: number;
  percentage: number;
}

interface VisitTypesDonutProps {
  data: VisitTypeItem[];
  loading?: boolean;
  error?: Error | null;
}

export const VisitTypesDonut: React.FC<VisitTypesDonutProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  const { theme } = useThemeStore();
  const isDark = theme === 'dark';

  const shades = isDark
    ? ['#ECECEC', '#B5B8C0', '#858892', '#5A5C66', '#3D3F47']
    : ['#111315', '#374151', '#6B7280', '#9CA3AF', '#D1D5DB'];

  const strokeColor = isDark ? '#2B2C30' : '#FFFFFF';
  const total = data.reduce((acc, curr) => acc + curr.count, 0);

  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={200}>
      <div className="grid grid-cols-1 sm:grid-cols-2 items-center gap-4">
        <div className="h-[180px] relative flex items-center justify-center">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={75}
                paddingAngle={3}
                dataKey="count"
              >
                {data.map((_, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={shades[index % shades.length]}
                    stroke={strokeColor}
                    strokeWidth={2}
                  />
                ))}
              </Pie>
              <Tooltip
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    const item = payload[0].payload as VisitTypeItem;
                    return (
                      <div className="bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] px-3 py-1.5 rounded-xl text-[11px] shadow-lg">
                        <div className="font-semibold">{item.name}</div>
                        <div className="font-mono">{item.count} visits ({item.percentage}%)</div>
                      </div>
                    );
                  }
                  return null;
                }}
              />
            </PieChart>
          </ResponsiveContainer>

          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none text-center">
            <span className="font-serif italic text-[24px] font-normal leading-none text-[#111315] dark:text-[#ECECEC]">
              {total}
            </span>
            <span className="text-[10px] uppercase font-sans tracking-wider text-[#6B7280] dark:text-[#A0A3AB] mt-1">
              Visits
            </span>
          </div>
        </div>

        <div className="space-y-1.5 pr-2">
          {data.map((item, index) => (
            <div
              key={item.name}
              className="flex items-center justify-between text-[12px]"
            >
              <div className="flex items-center gap-2 truncate">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: shades[index % shades.length] }}
                />
                <span className="text-neutral-800 dark:text-[#ECECEC] truncate font-normal">
                  {item.name}
                </span>
              </div>
              <span className="font-mono text-[11px] text-neutral-500 dark:text-[#A0A3AB] font-medium shrink-0 ml-2">
                {item.count}
              </span>
            </div>
          ))}
        </div>
      </div>
    </ChartWrapper>
  );
};
