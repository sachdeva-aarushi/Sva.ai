import React from 'react';
import { ChartWrapper } from './ChartWrapper';

interface ResponseTimeBulletChartProps {
  currentSeconds: number;
  targetSeconds?: number;
  maxSeconds?: number;
  loading?: boolean;
  error?: Error | null;
}

export const ResponseTimeBulletChart: React.FC<ResponseTimeBulletChartProps> = ({
  currentSeconds = 42,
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
      minHeight={120}
    >
      <div className="space-y-4 pt-1">
        <div className="flex items-baseline justify-between">
          <div>
            <span className="font-serif italic text-[36px] font-normal leading-none text-[#111315] dark:text-[#ECECEC]">
              {currentSeconds}s
            </span>
            <span className="text-[13px] text-[#6B7280] dark:text-[#A0A3AB] ml-2 font-medium">
              average accept speed
            </span>
          </div>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-medium border border-neutral-900 dark:border-[#ECECEC] bg-neutral-900 dark:bg-[#ECECEC] text-white dark:text-[#111315]">
            {isBeatingTarget ? `${targetSeconds - currentSeconds}s faster than 60s target` : `${currentSeconds - targetSeconds}s over target`}
          </span>
        </div>

        <div className="relative pt-2 pb-5">
          <div className="h-5 w-full rounded-full bg-hatch-diagonal border border-neutral-300 dark:border-[#38393E] relative overflow-hidden">
            <div
              style={{ width: `${targetPct}%` }}
              className="h-full bg-neutral-200/70 dark:bg-[#38393E]/70 border-r border-dashed border-neutral-400 dark:border-[#5A5C66]"
            />
            <div
              style={{ width: `${currentPct}%` }}
              className="absolute top-0.5 bottom-0.5 left-0.5 bg-[#111315] dark:bg-[#ECECEC] rounded-full transition-all duration-500"
            />
          </div>

          <div
            style={{ left: `${targetPct}%` }}
            className="absolute top-0 bottom-3 -translate-x-1/2 flex flex-col items-center pointer-events-none"
          >
            <div className="w-0.5 h-full bg-neutral-900 dark:bg-[#ECECEC]" />
            <div className="text-[10px] font-mono font-bold text-neutral-800 dark:text-[#ECECEC] mt-1 whitespace-nowrap">
              {targetSeconds}s target
            </div>
          </div>

          <div className="flex justify-between text-[10px] font-mono text-neutral-400 dark:text-[#6E717A] mt-2">
            <span>0s</span>
            <span>30s</span>
            <span>60s target</span>
            <span>90s</span>
          </div>
        </div>
      </div>
    </ChartWrapper>
  );
};
