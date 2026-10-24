import React from 'react';
import { CaregiverVisit, VisitStatus } from '@/types';
import { BentoCard } from '@/components/bento/BentoCard';
import { CheckCircle2, Clock, MapPin, ArrowRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface TodaysVisitsListProps {
  visits: CaregiverVisit[];
  onUpdateStatus?: (id: string, status: VisitStatus) => void;
}

export const TodaysVisitsList: React.FC<TodaysVisitsListProps> = ({
  visits,
  onUpdateStatus,
}) => {
  const navigate = useNavigate();

  return (
    <BentoCard
      title="Today's Schedule"
      subtitle="4 visits across Lucknow East"
      action={
        <button
          onClick={() => navigate('/visits')}
          className="text-xs font-medium text-neutral-800 dark:text-[#ECECEC] hover:underline inline-flex items-center gap-1"
        >
          <span>All visits</span>
          <ArrowRight className="w-3 h-3" />
        </button>
      }
    >
      <div className="space-y-3">
        {visits.map((v, idx) => {
          const isDone = v.status === 'done';
          const isNext = v.status === 'confirmed' && idx === 2;

          let statusBadge = 'border-neutral-300 dark:border-[#4B4D54] bg-neutral-100 dark:bg-[#38393E] text-neutral-800 dark:text-[#ECECEC]';
          if (v.status === 'done') {
            statusBadge = 'border-neutral-200 dark:border-[#38393E] bg-neutral-50 dark:bg-[#242528] text-neutral-500 line-through';
          } else if (v.status === 'on_the_way') {
            statusBadge = 'border-neutral-900 dark:border-[#ECECEC] bg-neutral-900 dark:bg-[#ECECEC] text-white dark:text-[#111315]';
          }

          return (
            <div
              key={v.id}
              className={`p-3.5 rounded-2xl border transition-all flex items-center justify-between gap-3 ${
                isDone
                  ? 'border-neutral-200/60 dark:border-[#38393E]/60 opacity-60'
                  : 'border-neutral-200 dark:border-[#38393E] bg-white dark:bg-[#2B2C30]'
              }`}
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-7 h-7 rounded-full border border-neutral-300 dark:border-[#4B4D54] flex items-center justify-center font-mono text-xs text-neutral-600 dark:text-[#A0A3AB] shrink-0">
                  {idx + 1}
                </div>

                <div className="truncate">
                  <div className="flex items-center gap-2">
                    <span className="text-[13px] font-semibold text-neutral-900 dark:text-[#ECECEC] truncate">
                      {v.patientName}
                    </span>
                    <span className="text-[11px] font-mono text-neutral-500">
                      {v.scheduledTime}
                    </span>
                  </div>
                  <div className="text-xs text-neutral-500 dark:text-[#A0A3AB] truncate">
                    {v.careType} • {v.area}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-mono uppercase tracking-wider font-medium border ${statusBadge}`}>
                  {v.status.replace('_', ' ')}
                </span>

                {!isDone && onUpdateStatus && (
                  <button
                    onClick={() => {
                      if (v.status === 'confirmed') onUpdateStatus(v.id, 'on_the_way');
                      else if (v.status === 'on_the_way') onUpdateStatus(v.id, 'arrived');
                      else if (v.status === 'arrived') onUpdateStatus(v.id, 'done');
                    }}
                    className="px-2.5 py-1 rounded-full text-[11px] font-medium border border-neutral-300 dark:border-[#4B4D54] hover:bg-neutral-100 dark:hover:bg-[#38393E] transition-colors"
                  >
                    {v.status === 'confirmed' && 'Start route'}
                    {v.status === 'on_the_way' && 'Arrived'}
                    {v.status === 'arrived' && 'Mark done'}
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </BentoCard>
  );
};
