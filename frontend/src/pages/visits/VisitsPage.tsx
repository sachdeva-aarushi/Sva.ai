import React, { useState } from 'react';
import { BentoCard } from '@/components/bento/BentoCard';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api/client';
import { TodaysVisitsList } from '@/features/visits/TodaysVisitsList';
import { TodaysRouteMap } from '@/features/visits/TodaysRouteMap';

export const VisitsPage: React.FC = () => {
  const [tab, setTab] = useState<'today' | 'upcoming' | 'done'>('today');
  const { data: visits = [] } = useQuery({
    queryKey: ['caregiver_visits'],
    queryFn: () => api.getVisits(),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
            My Visits
          </h1>
          <p className="text-sm text-neutral-500 dark:text-[#A0A3AB] mt-1">
            Today's patient route, arrival check-ins, and visit notes.
          </p>
        </div>

        <div className="flex items-center gap-1.5 p-1 rounded-full border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30]">
          {(['today', 'upcoming', 'done'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-3.5 py-1 rounded-full text-xs font-medium capitalize transition-colors ${
                tab === t
                  ? 'bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315]'
                  : 'text-neutral-600 dark:text-[#A0A3AB]'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <TodaysVisitsList visits={visits} />
        </div>
        <div className="lg:col-span-5">
          <TodaysRouteMap visits={visits} />
        </div>
      </div>
    </div>
  );
};

export default VisitsPage;
