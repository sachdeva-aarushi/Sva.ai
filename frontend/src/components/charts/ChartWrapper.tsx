import React from 'react';
import { cn } from '@/lib/utils';
import { AlertCircle, RefreshCw } from 'lucide-react';

export interface ChartWrapperProps {
  data: unknown;
  loading?: boolean;
  error?: Error | string | null;
  minHeight?: number | string;
  className?: string;
  emptyMessage?: string;
  onRetry?: () => void;
  children: React.ReactNode;
}

export const ChartWrapper: React.FC<ChartWrapperProps> = ({
  data,
  loading = false,
  error = null,
  minHeight = 240,
  className,
  emptyMessage = 'No data available',
  onRetry,
  children,
}) => {
  const heightStyle = typeof minHeight === 'number' ? `${minHeight}px` : minHeight;

  if (loading) {
    return (
      <div
        style={{ minHeight: heightStyle }}
        className={cn(
          'w-full flex flex-col justify-end gap-3 p-4 animate-pulse rounded-2xl bg-neutral-100/60 dark:bg-[#242528]',
          className
        )}
        aria-busy="true"
        aria-label="Loading chart data"
      >
        <div className="w-1/3 h-3 bg-neutral-200 dark:bg-[#38393E] rounded-full mb-auto" />
        <div className="grid grid-cols-6 gap-2 items-end h-36">
          <div className="bg-neutral-200 dark:bg-[#38393E] rounded-t-lg h-16" />
          <div className="bg-neutral-200 dark:bg-[#38393E] rounded-t-lg h-28" />
          <div className="bg-neutral-200 dark:bg-[#38393E] rounded-t-lg h-20" />
          <div className="bg-neutral-200 dark:bg-[#38393E] rounded-t-lg h-32" />
          <div className="bg-neutral-200 dark:bg-[#38393E] rounded-t-lg h-24" />
          <div className="bg-neutral-200 dark:bg-[#38393E] rounded-t-lg h-36" />
        </div>
        <div className="w-full h-2 bg-neutral-200 dark:bg-[#38393E] rounded-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div
        style={{ minHeight: heightStyle }}
        className={cn(
          'w-full flex flex-col items-center justify-center p-6 text-center border border-dashed border-neutral-300 dark:border-[#38393E] rounded-2xl bg-neutral-50/40 dark:bg-[#242528]/40',
          className
        )}
        role="alert"
      >
        <AlertCircle className="w-5 h-5 text-neutral-600 dark:text-[#A0A3AB] mb-2 stroke-[1.5]" />
        <p className="text-[13px] text-neutral-800 dark:text-[#ECECEC] font-medium">
          {typeof error === 'string' ? error : error.message || 'Failed to load chart'}
        </p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="mt-3 inline-flex items-center gap-1.5 px-3 py-1 text-[12px] font-medium rounded-full border border-neutral-300 dark:border-[#4B4D54] bg-white dark:bg-[#2B2C30] text-neutral-800 dark:text-[#ECECEC] hover:bg-neutral-100 dark:hover:bg-[#38393E] transition-colors"
          >
            <RefreshCw className="w-3 h-3" />
            Retry
          </button>
        )}
      </div>
    );
  }

  const isEmpty =
    !data ||
    (Array.isArray(data) && data.length === 0) ||
    (typeof data === 'object' && Object.keys(data as object).length === 0);

  if (isEmpty) {
    return (
      <div
        style={{ minHeight: heightStyle }}
        className={cn(
          'w-full flex items-center justify-center p-6 text-center border border-dashed border-neutral-200 dark:border-[#38393E] rounded-2xl',
          className
        )}
      >
        <p className="text-[13px] text-neutral-500 dark:text-[#A0A3AB] font-normal">
          {emptyMessage}
        </p>
      </div>
    );
  }

  return (
    <div
      style={{ minHeight: heightStyle }}
      className={cn('w-full relative', className)}
    >
      {children}
    </div>
  );
};
