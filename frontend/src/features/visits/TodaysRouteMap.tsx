import React from 'react';
import { CaregiverVisit } from '@/types';
import { BentoCard } from '@/components/bento/BentoCard';
import { MapPin, Navigation, Compass } from 'lucide-react';
import { useThemeStore } from '@/stores/themeStore';

interface TodaysRouteMapProps {
  visits: CaregiverVisit[];
}

export const TodaysRouteMap: React.FC<TodaysRouteMapProps> = ({ visits }) => {
  const { theme } = useThemeStore();
  const isDark = theme === 'dark';

  return (
    <BentoCard
      title="Today's Route"
      subtitle="Optimized loop: Gomti Nagar → Hazratganj → Indira Nagar → Mahanagar"
      action={
        <span className="text-[11px] font-mono text-neutral-500 dark:text-[#A0A3AB]">
          11.2 km total
        </span>
      }
    >
      <div className="relative h-[220px] rounded-[22px] border border-neutral-200 dark:border-[#38393E] bg-neutral-100 dark:bg-[#242528] overflow-hidden flex items-center justify-center">
        {/* Subtle coordinate dot pattern */}
        <div className="absolute inset-0 bg-[radial-gradient(var(--border-strong)_1px,transparent_1px)] [background-size:16px_16px] opacity-60" />

        {/* Route Connecting Lines */}
        <svg className="absolute inset-0 w-full h-full pointer-events-none">
          <path
            d="M 60 160 Q 140 130 200 90 T 320 60 T 420 140"
            fill="none"
            stroke={isDark ? '#ECECEC' : '#111315'}
            strokeWidth="2"
            strokeDasharray="4 4"
            className="opacity-70"
          />
        </svg>

        {/* Pins for visits */}
        {visits.map((v, i) => {
          const positions = [
            { left: '14%', top: '65%' },
            { left: '42%', top: '35%' },
            { left: '68%', top: '22%' },
            { left: '86%', top: '55%' },
          ];
          const pos = positions[i % positions.length];
          const isDone = v.status === 'done';

          return (
            <div
              key={v.id}
              style={{ ...pos }}
              className="absolute -translate-x-1/2 -translate-y-1/2 z-10 flex flex-col items-center group cursor-pointer"
            >
              <div
                className={`w-7 h-7 rounded-full flex items-center justify-center font-mono text-[11px] font-bold border transition-transform group-hover:scale-110 shadow-sm ${
                  isDone
                    ? 'bg-neutral-200 dark:bg-[#38393E] border-neutral-400 text-neutral-600 dark:text-neutral-400'
                    : 'bg-[#111315] dark:bg-[#ECECEC] border-white dark:border-[#111315] text-white dark:text-[#111315]'
                }`}
              >
                {i + 1}
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-white/90 dark:bg-[#2B2C30]/90 border border-neutral-300 dark:border-[#38393E] shadow-2xs mt-1 whitespace-nowrap text-neutral-800 dark:text-[#ECECEC]">
                {v.patientName.split(' ')[0]} ({v.scheduledTime})
              </span>
            </div>
          );
        })}

        {/* Caregiver live location dot */}
        <div
          style={{ left: '46%', top: '48%' }}
          className="absolute z-20 flex items-center gap-1.5 px-2 py-1 rounded-full bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] text-[10px] font-medium shadow-md"
        >
          <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-ping" />
          <span>My location</span>
        </div>
      </div>

      <div className="flex items-center justify-between text-[11px] text-neutral-500 dark:text-[#A0A3AB] pt-3">
        <div className="flex items-center gap-1.5">
          <Navigation className="w-3.5 h-3.5" />
          <span>Next stop: Indira Nagar (12 mins drive)</span>
        </div>
        <span className="font-mono">Google Maps synced</span>
      </div>
    </BentoCard>
  );
};
