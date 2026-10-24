import React from 'react';
import { ChartWrapper } from './ChartWrapper';
import { UrgencyLevel } from '@/types';

interface UrgencySegment {
  urgency: UrgencyLevel;
  label: string;
  count: number;
  percentage: number;
}

interface GreyscaleSegmentedBarProps {
  data: UrgencySegment[];
  loading?: boolean;
  error?: Error | null;
}

export const GreyscaleSegmentedBar: React.FC<GreyscaleSegmentedBarProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={110}>
      <div className="space-y-4">
        {/* Segmented Bar */}
        <div className="h-6 w-full rounded-full border border-neutral-300 p-0.5 flex overflow-hidden bg-neutral-100">
          {data.map((seg) => {
            let segmentStyle = 'bg-neutral-300';
            if (seg.urgency === 'routine') {
              segmentStyle = 'bg-white border-r border-neutral-300';
            } else if (seg.urgency === 'same-day') {
              segmentStyle = 'bg-[#D1D5DB] border-r border-neutral-400';
            } else if (seg.urgency === 'immediate') {
              segmentStyle = 'bg-[#111315] text-white';
            } else if (seg.urgency === 'emergency') {
              // Safety exception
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

        {/* Legend row with urgency tokens */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-1">
          {data.map((seg) => {
            let badgeClass = 'border border-neutral-300 bg-white text-neutral-800';
            if (seg.urgency === 'same-day') {
              badgeClass = 'border border-neutral-300 bg-neutral-200 text-neutral-900';
            } else if (seg.urgency === 'immediate') {
              badgeClass = 'border border-neutral-900 bg-neutral-900 text-white';
            } else if (seg.urgency === 'emergency') {
              badgeClass = 'border border-red-600 bg-red-600 text-white';
            }

            return (
              <div
                key={seg.urgency}
                className="flex items-center justify-between p-2 rounded-2xl border border-neutral-200/80 bg-neutral-50/50"
              >
                <div className="flex items-center gap-1.5 truncate">
                  <span
                    className={`px-2 py-0.5 text-[10px] rounded-full uppercase tracking-wider ${badgeClass}`}
                  >
                    {seg.label}
                  </span>
                </div>
                <div className="text-right">
                  <span className="font-mono text-[12px] font-semibold text-neutral-900">
                    {seg.count}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </ChartWrapper>
  );
};
