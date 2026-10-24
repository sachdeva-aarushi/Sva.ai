import React from 'react';
import { cn } from '@/lib/utils';

export interface BentoCardProps {
  title?: React.ReactNode;
  subtitle?: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
  headerClassName?: string;
  children: React.ReactNode;
  notched?: boolean;
  padding?: 'sm' | 'md' | 'lg' | 'none';
  onClick?: () => void;
  id?: string;
}

export const BentoCard: React.FC<BentoCardProps> = ({
  title,
  subtitle,
  action,
  className,
  headerClassName,
  children,
  notched = false,
  padding = 'lg',
  onClick,
  id,
}) => {
  const paddingMap = {
    none: 'p-0',
    sm: 'p-4',
    md: 'p-6',
    lg: 'p-7',
  };

  return (
    <div
      id={id}
      onClick={onClick}
      className={cn(
        'bento-card relative rounded-[28px] border transition-all duration-200',
        'bg-white dark:bg-[#2B2C30] border-[#E5E7EB] dark:border-[#38393E]',
        'shadow-[0_1px_3px_0_rgba(0,0,0,0.02),0_2px_8px_-2px_rgba(0,0,0,0.03)] dark:shadow-[0_1px_3px_0_rgba(0,0,0,0.2)]',
        onClick && 'cursor-pointer hover:border-[#D1D5DB] dark:hover:border-[#4B4D54]',
        notched && 'overflow-visible',
        paddingMap[padding],
        className
      )}
    >
      {(title || subtitle || action) && (
        <div
          className={cn(
            'flex items-start justify-between gap-4 mb-5',
            headerClassName
          )}
        >
          <div className="space-y-0.5">
            {title && (
              <div className="text-[14px] font-semibold tracking-tight text-[#111315] dark:text-[#ECECEC]">
                {title}
              </div>
            )}
            {subtitle && (
              <div className="text-[12px] text-[#6B7280] dark:text-[#A0A3AB] font-normal">
                {subtitle}
              </div>
            )}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      {children}
    </div>
  );
};
