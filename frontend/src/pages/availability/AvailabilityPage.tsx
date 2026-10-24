import React, { useState } from 'react';
import { BentoCard } from '@/components/bento/BentoCard';
import { useSessionStore } from '@/stores/sessionStore';
import { Check, Clock, MapPin } from 'lucide-react';

export const AvailabilityPage: React.FC = () => {
  const { caregiver, toggleAvailability } = useSessionStore();
  const [radius, setRadius] = useState(6.5);
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  const hours = ['09:00', '11:00', '13:00', '15:00', '17:00', '19:00'];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
            Availability & Service Area
          </h1>
          <p className="text-sm text-neutral-500 dark:text-[#A0A3AB] mt-1">
            Weekly working slots, instant break toggle, and dispatch radius.
          </p>
        </div>

        <button
          onClick={toggleAvailability}
          className={`px-4 py-2 rounded-full text-xs font-medium border transition-colors ${
            caregiver.isAvailableNow
              ? 'bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] border-transparent'
              : 'bg-white dark:bg-[#2B2C30] text-neutral-800 dark:text-[#ECECEC] border-neutral-300 dark:border-[#38393E]'
          }`}
        >
          {caregiver.isAvailableNow ? 'Available now' : 'On break'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <BentoCard className="lg:col-span-8" title="Weekly Slot Grid" subtitle="Tap to set available working hours">
          <div className="overflow-x-auto">
            <div className="min-w-[420px] space-y-2">
              <div className="grid grid-cols-7 gap-2 text-center text-xs font-mono text-neutral-500 dark:text-[#A0A3AB]">
                {days.map((d) => (
                  <div key={d}>{d}</div>
                ))}
              </div>
              {hours.map((h) => (
                <div key={h} className="grid grid-cols-7 gap-2">
                  {days.map((d) => (
                    <button
                      key={`${d}-${h}`}
                      className="p-2 rounded-xl text-center text-[11px] font-mono border border-neutral-200 dark:border-[#38393E] bg-white dark:bg-[#242528] hover:border-neutral-900 dark:hover:border-white transition-colors"
                    >
                      {h}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </div>
        </BentoCard>

        <BentoCard className="lg:col-span-4" title="Service Radius" subtitle="Maximum travel distance from home">
          <div className="space-y-4 pt-2">
            <div className="flex items-baseline justify-between">
              <span className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
                {radius} km
              </span>
              <span className="text-xs text-neutral-500 font-mono">Lucknow East Hub</span>
            </div>

            <input
              type="range"
              min="2"
              max="15"
              step="0.5"
              value={radius}
              onChange={(e) => setRadius(parseFloat(e.target.value))}
              className="w-full accent-neutral-900 dark:accent-white cursor-pointer"
            />

            <p className="text-xs text-neutral-500 dark:text-[#A0A3AB] leading-relaxed">
              Covers Gomti Nagar, Indira Nagar, Mahanagar, Hazratganj, and Aliganj.
            </p>
          </div>
        </BentoCard>
      </div>
    </div>
  );
};

export default AvailabilityPage;
