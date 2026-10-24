import React from 'react';
import { ChartWrapper } from './ChartWrapper';
import { UrgencyLevel } from '@/types';

export interface UrgencySegment {
  urgency: UrgencyLevel;
  label: string;
  count: number;
  percentage: number;
}

interface CaregiverUrgencyBarProps {
  data: UrgencySegment[];
  loading?: boolean;
  error?: Error | null;
}

export const CaregiverUrgencyBar: React.FC<CaregiverUrgencyBarProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={100}>
      <div className="space-y-4">
        <div className="h-5 w-full rounded-full border border-neutral-300 dark:border-[#38393E] p-0.5 flex overflow-hidden bg-neutral-100 dark:bg-[#242528]">
          {data.map((seg) => {
            let segmentStyle = 'bg-neutral-300 dark:bg-[#38393E]';
            if (seg.urgency === 'routine') {
              segmentStyle = 'bg-white dark:bg-[#2B2C30] border-r border-neutral-300 dark:border-[#38393E]';
            } else if (seg.urgency === 'same-day') {
              segmentStyle = 'bg-[#D1D5DB] dark:bg-[#4B4D54] border-r border-neutral-400 dark:border-[#5A5C66]';
            } else if (seg.urgency === 'immediate') {
              segmentStyle = 'bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315]';
            } else if (seg.urgency === 'emergency') {
              segmentStyle = 'bg-[#DC2626] text-white';
            }

            return (
              <div
                key={seg.urgency}
                style={{ width: `${seg.percentage}%` }}
                className={`h-full transition-all duration-300 first:rounded-l-full last:rounded-r-full flex items-center justify-center text-[10px] font-mono ${segmentStyle}`}
                title={`${seg.label}: ${seg.count} (${seg.percentage}%)`}
              >
                {seg.percentage >= 15 ? `${seg.percentage}%` : ''}
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1">
          {data.map((seg) => {
            let badgeClass = 'border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] text-neutral-800 dark:text-[#ECECEC]';
            if (seg.urgency === 'same-day') {
              badgeClass = 'border border-neutral-300 dark:border-[#4B4D54] bg-neutral-200 dark:bg-[#38393E] text-neutral-900 dark:text-[#ECECEC]';
            } else if (seg.urgency === 'immediate') {
              badgeClass = 'border border-neutral-900 dark:border-[#ECECEC] bg-neutral-900 dark:bg-[#ECECEC] text-white dark:text-[#111315]';
            } else if (seg.urgency === 'emergency') {
              badgeClass = 'border border-red-600 bg-red-600 text-white';
            }

            return (
              <div
                key={seg.urgency}
                className="flex items-center justify-between p-2 rounded-2xl border border-neutral-200/80 dark:border-[#38393E] bg-neutral-50/50 dark:bg-[#242528]/50"
              >
                <span
                  className={`px-2 py-0.5 text-[10px] rounded-full uppercase tracking-wider font-semibold ${badgeClass}`}
                >
                  {seg.label}
                </span>
                <span className="font-mono text-[12px] font-semibold text-neutral-900 dark:text-[#ECECEC]">
                  {seg.count}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </ChartWrapper>
  );
};
