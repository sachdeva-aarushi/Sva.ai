import React from 'react';
import { CaregiverVisit } from '@/types';
import { Navigation, Phone, Clock, MapPin, ArrowUpRight } from 'lucide-react';
import { BentoCard } from '@/components/bento/BentoCard';

interface NextVisitCardProps {
  visit?: CaregiverVisit;
}

export const NextVisitCard: React.FC<NextVisitCardProps> = ({ visit }) => {
  if (!visit) {
    return (
      <BentoCard title="Next Visit" subtitle="Your upcoming scheduled patient">
        <p className="text-xs text-neutral-500 py-4">No more visits scheduled for today.</p>
      </BentoCard>
    );
  }

  const handleNavigate = () => {
    window.open(`https://maps.google.com/?q=${encodeURIComponent(visit.address + ', ' + visit.city)}`, '_blank');
  };

  const handleCall = () => {
    window.location.href = `tel:${visit.phone}`;
  };

  return (
    <BentoCard
      title="Next Visit"
      subtitle="Scheduled departure in 15 mins"
      action={
        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono bg-neutral-100 dark:bg-[#38393E] text-neutral-800 dark:text-[#ECECEC] border border-neutral-300 dark:border-[#4B4D54]">
          {visit.distanceKm} km away
        </span>
      }
    >
      <div className="space-y-4">
        <div>
          <div className="flex items-baseline justify-between">
            <h2 className="font-serif italic text-2xl font-normal text-neutral-900 dark:text-[#ECECEC]">
              {visit.patientName}
            </h2>
            <span className="font-mono text-sm font-semibold text-neutral-900 dark:text-[#ECECEC]">
              {visit.scheduledTime}
            </span>
          </div>
          <div className="text-xs font-medium text-neutral-700 dark:text-[#A0A3AB] mt-0.5">
            {visit.careType} ({visit.patientAge}y)
          </div>
        </div>

        <div className="flex items-start gap-2 text-xs text-neutral-600 dark:text-[#A0A3AB] bg-neutral-50 dark:bg-[#242528] p-3 rounded-2xl border border-neutral-200 dark:border-[#38393E]">
          <MapPin className="w-4 h-4 shrink-0 text-neutral-500 mt-0.5" />
          <span className="line-clamp-2">{visit.address}, {visit.area}</span>
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-1">
          {/* Primary Pill Button with nested circular arrow */}
          <button
            onClick={handleNavigate}
            className="flex-1 inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-full bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] hover:opacity-90 transition-all font-medium text-[13px] shadow-sm"
          >
            <span>Navigate</span>
            <div className="w-5 h-5 rounded-full bg-white/20 dark:bg-black/15 flex items-center justify-center">
              <Navigation className="w-3 h-3 text-white dark:text-[#111315]" />
            </div>
          </button>

          {/* Secondary Outlined Pill */}
          <button
            onClick={handleCall}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-full border border-neutral-300 dark:border-[#4B4D54] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-neutral-800 dark:text-[#ECECEC] text-[13px] font-medium transition-colors"
          >
            <Phone className="w-3.5 h-3.5" />
            <span>Call patient</span>
          </button>
        </div>
      </div>
    </BentoCard>
  );
};
