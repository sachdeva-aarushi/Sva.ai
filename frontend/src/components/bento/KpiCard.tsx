import React, { useEffect, useRef, useState } from 'react';
import { cn } from '@/lib/utils';
import { MiniSparkline } from '../charts/MiniSparkline';
import { gsapPresets } from '@/lib/motion/presets';

export interface KpiCardProps {
  label: string;
  value: number | string;
  unit?: string;
  subtext?: string;
  delta?: {
    value: string;
    trend: 'up' | 'down' | 'neutral';
  };
  sparklineData?: number[];
  className?: string;
  badge?: string;
  animateValue?: boolean;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  unit,
  subtext,
  delta,
  sparklineData,
  className,
  badge,
  animateValue = true,
}) => {
  const isNumber = typeof value === 'number';
  const [displayValue, setDisplayValue] = useState<number | string>(isNumber ? 0 : value);
  const animatedRef = useRef(false);

  useEffect(() => {
    if (isNumber && animateValue && !animatedRef.current) {
      animatedRef.current = true;
      const targetObj = { value: 0 };
      const decimals = value.toString().includes('.') ? 1 : 0;
      gsapPresets.animateCountUp(targetObj, value as number, (curr) => {
        setDisplayValue(curr);
      }, decimals);
    } else {
      setDisplayValue(value);
    }
  }, [value, isNumber, animateValue]);

  return (
    <div
      className={cn(
        'bento-card bg-white dark:bg-[#2B2C30] rounded-[26px] p-6 border border-[#E5E7EB] dark:border-[#38393E]',
        'shadow-[0_1px_3px_0_rgba(0,0,0,0.02),0_2px_8px_-2px_rgba(0,0,0,0.03)] dark:shadow-[0_1px_3px_0_rgba(0,0,0,0.2)]',
        'flex flex-col justify-between min-h-[148px] relative group transition-all duration-200',
        className
      )}
    >
      <div className="flex items-center justify-between">
        <span className="text-[12px] font-medium tracking-wide uppercase text-[#6B7280] dark:text-[#A0A3AB]">
          {label}
        </span>
        {badge && (
          <span className="px-2.5 py-0.5 text-[11px] font-medium rounded-full border border-neutral-300 dark:border-[#4B4D54] text-neutral-800 dark:text-[#ECECEC] bg-neutral-50 dark:bg-[#242528]">
            {badge}
          </span>
        )}
      </div>

      <div className="flex items-baseline gap-1.5 my-2">
        <span className="font-serif italic text-[36px] sm:text-[40px] font-normal tracking-tight text-[#111315] dark:text-[#ECECEC] leading-none">
          {displayValue}
        </span>
        {unit && (
          <span className="text-[14px] text-[#6B7280] dark:text-[#A0A3AB] font-sans font-medium">
            {unit}
          </span>
        )}
      </div>

      <div className="flex items-center justify-between pt-1">
        <div className="flex items-center gap-1.5 text-[12px] text-[#525866] dark:text-[#A0A3AB]">
          {delta && (
            <span
              className={cn(
                'inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium border',
                delta.trend === 'up'
                  ? 'border-neutral-900 dark:border-[#ECECEC] bg-neutral-900 dark:bg-[#ECECEC] text-white dark:text-[#111315]'
                  : delta.trend === 'down'
                  ? 'border-neutral-300 dark:border-[#4B4D54] bg-neutral-100 dark:bg-[#38393E] text-neutral-800 dark:text-[#ECECEC]'
                  : 'border-neutral-200 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] text-neutral-600 dark:text-[#A0A3AB]'
              )}
            >
              {delta.trend === 'up' && '↑ '}
              {delta.trend === 'down' && '↓ '}
              {delta.value}
            </span>
          )}
          {subtext && <span>{subtext}</span>}
        </div>

        {sparklineData && sparklineData.length > 0 && (
          <div className="shrink-0 opacity-80 group-hover:opacity-100 transition-opacity">
            <MiniSparkline data={sparklineData} width={76} height={24} />
          </div>
        )}
      </div>
    </div>
  );
};
