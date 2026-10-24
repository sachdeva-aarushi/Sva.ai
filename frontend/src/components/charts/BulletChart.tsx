import React from 'react';
import { ChartWrapper } from './ChartWrapper';

interface BulletChartProps {
  currentSeconds: number; // e.g. 48s
  targetSeconds: number;  // e.g. 60s SLA
  maxSeconds?: number;    // e.g. 90s
  loading?: boolean;
  error?: Error | null;
}

export const BulletChart: React.FC<BulletChartProps> = ({
  currentSeconds = 48,
  targetSeconds = 60,
  maxSeconds = 90,
  loading = false,
  error = null,
}) => {
  const currentPct = Math.min(100, (currentSeconds / maxSeconds) * 100);
  const targetPct = Math.min(100, (targetSeconds / maxSeconds) * 100);
  const isBeatingTarget = currentSeconds <= targetSeconds;

  return (
    <ChartWrapper
      data={{ currentSeconds, targetSeconds }}
      loading={loading}
      error={error}
      minHeight={130}
    >
      <div className="space-y-4 pt-1">
        {/* KPI Callout row */}
        <div className="flex items-baseline justify-between">
          <div>
            <span className="font-serif italic text-[36px] font-normal leading-none text-[#111315]">
              {currentSeconds}s
            </span>
            <span className="text-[13px] text-[#6B7280] ml-2 font-medium">
              median match speed
            </span>
          </div>
          <div className="text-right">
            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-medium border border-neutral-900 bg-neutral-900 text-white">
              {isBeatingTarget ? `12s faster than SLA` : `${currentSeconds - targetSeconds}s over SLA`}
            </span>
          </div>
        </div>

        {/* Bullet Gauge Track */}
        <div className="relative pt-2 pb-6">
          {/* Background track: hatched pattern for remaining ceiling */}
          <div className="h-6 w-full rounded-full bg-hatch-diagonal border border-neutral-300 relative overflow-hidden">
            {/* Target zone fill: light neutral grey */}
            <div
              style={{ width: `${targetPct}%` }}
              className="h-full bg-neutral-200/80 border-r border-dashed border-neutral-400"
            />
            {/* Actual performance bar: Solid near-black pill */}
            <div
              style={{ width: `${currentPct}%` }}
              className="absolute top-1 bottom-1 left-1 bg-[#111315] rounded-full transition-all duration-500 shadow-sm"
            />
          </div>

          {/* SLA target vertical marker marker pin */}
          <div
            style={{ left: `${targetPct}%` }}
            className="absolute top-0 bottom-4 -translate-x-1/2 flex flex-col items-center pointer-events-none"
          >
            <div className="w-0.5 h-full bg-neutral-900" />
            <div className="text-[10px] font-mono font-bold text-neutral-800 mt-1 whitespace-nowrap">
              {targetSeconds}s SLA
            </div>
          </div>

          {/* Scale labels */}
          <div className="flex justify-between text-[10px] font-mono text-neutral-400 mt-2">
            <span>0s</span>
            <span>30s</span>
            <span>60s (target)</span>
            <span>90s (max)</span>
          </div>
        </div>
      </div>
    </ChartWrapper>
  );
};
