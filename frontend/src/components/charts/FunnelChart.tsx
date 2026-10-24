import React from 'react';
import { ChartWrapper } from './ChartWrapper';

interface FunnelStage {
  stage: string;
  count: number;
  percentage: number;
}

interface FunnelChartProps {
  data: FunnelStage[];
  loading?: boolean;
  error?: Error | null;
}

export const FunnelChart: React.FC<FunnelChartProps> = ({
  data,
  loading = false,
  error = null,
}) => {
  return (
    <ChartWrapper data={data} loading={loading} error={error} minHeight={200}>
      <div className="space-y-3 pt-1">
        {data.map((stage, idx) => {
          // Grayscale shading getting deeper towards completion
          const fillWidth = `${stage.percentage}%`;
          const isLast = idx === data.length - 1;

          return (
            <div key={stage.stage} className="space-y-1">
              <div className="flex items-center justify-between text-[12px]">
                <span className="text-neutral-800 font-medium">
                  {stage.stage}
                </span>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-neutral-900 font-semibold text-[12px]">
                    {stage.count}
                  </span>
                  <span className="font-mono text-neutral-500 text-[11px] w-9 text-right">
                    {stage.percentage}%
                  </span>
                </div>
              </div>

              {/* Progress track with diagonal hatch for remaining */}
              <div className="h-3 w-full bg-hatch-diagonal rounded-full border border-neutral-200 overflow-hidden relative">
                <div
                  style={{ width: fillWidth }}
                  className={`h-full rounded-full transition-all duration-500 ${
                    isLast ? 'bg-[#111315]' : 'bg-[#374151]'
                  }`}
                />
              </div>
            </div>
          );
        })}
      </div>
    </ChartWrapper>
  );
};
