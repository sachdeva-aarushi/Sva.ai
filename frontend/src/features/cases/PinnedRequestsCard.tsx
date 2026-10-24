import React, { useState, useEffect } from 'react';
import { CaregiverCase } from '@/types';
import { BentoCard } from '@/components/bento/BentoCard';
import { getUrgencyBadgeClasses } from '@/lib/utils';
import { Clock, Check, X, ArrowRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

interface PinnedRequestsCardProps {
  requests: CaregiverCase[];
  onAccept: (id: string) => void;
  onDecline: (id: string) => void;
}

export const PinnedRequestsCard: React.FC<PinnedRequestsCardProps> = ({
  requests,
  onAccept,
  onDecline,
}) => {
  const navigate = useNavigate();
  const [ticker, setTicker] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setTicker((t) => t + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  if (!requests || requests.length === 0) {
    return (
      <BentoCard title="New Requests" subtitle="Matched to your skills and route">
        <p className="text-xs text-neutral-500 py-3">No pending patient requests right now.</p>
      </BentoCard>
    );
  }

  return (
    <BentoCard
      title="New Requests Matched to You"
      subtitle={`${requests.length} requests awaiting your confirmation`}
    >
      <div className="space-y-3">
        {requests.map((req) => {
          const remainingSla = Math.max(0, req.slaSecondsRemaining - ticker);
          const isExpiring = remainingSla <= 15;

          return (
            <div
              key={req.id}
              className="p-4 rounded-[22px] border border-neutral-200 dark:border-[#38393E] bg-neutral-50/70 dark:bg-[#242528]/70 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 transition-all"
            >
              <div className="space-y-1.5 flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] uppercase tracking-wider font-semibold ${getUrgencyBadgeClasses(
                      req.triage.urgency
                    )}`}
                  >
                    {req.triage.urgency}
                  </span>
                  <span className="font-semibold text-[14px] text-neutral-900 dark:text-[#ECECEC] truncate">
                    {req.patientName}
                  </span>
                  <span className="text-[11px] font-mono text-neutral-500 dark:text-[#A0A3AB]">
                    {req.patientAge}y • {req.distanceKm} km away
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-white dark:bg-[#2B2C30] border border-neutral-300 dark:border-[#4B4D54]">
                    {req.match.score}% match
                  </span>
                </div>

                <div className="text-xs text-neutral-700 dark:text-[#A0A3AB]">
                  <strong className="text-neutral-900 dark:text-[#ECECEC]">
                    {req.triage.careType}:
                  </strong>{' '}
                  {req.match.reason}
                </div>

                <div className="flex items-center gap-3 text-[11px] text-neutral-500 font-mono pt-0.5">
                  <span>Slot: {req.scheduledTime}</span>
                  <span>•</span>
                  <span>Fee: ₹{req.priceInr}</span>
                  <span>•</span>
                  <button
                    onClick={() => navigate(`/cases/${req.id}`)}
                    className="underline hover:text-neutral-900 dark:hover:text-white"
                  >
                    View detail
                  </button>
                </div>
              </div>

              {/* SLA & Action Buttons */}
              <div className="flex items-center gap-2.5 shrink-0 w-full sm:w-auto justify-between sm:justify-end border-t sm:border-t-0 pt-2 sm:pt-0 border-neutral-200 dark:border-[#38393E]">
                <div
                  className={`flex items-center gap-1 font-mono text-[11px] ${
                    isExpiring
                      ? 'text-red-600 dark:text-red-400 font-bold'
                      : 'text-neutral-500 dark:text-[#A0A3AB]'
                  }`}
                >
                  <Clock className="w-3.5 h-3.5" />
                  <span>{remainingSla}s</span>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => onDecline(req.id)}
                    className="px-3.5 py-1.5 rounded-full border border-neutral-300 dark:border-[#4B4D54] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-xs font-medium text-neutral-700 dark:text-[#ECECEC] transition-colors"
                  >
                    Not now
                  </button>

                  <button
                    onClick={() => onAccept(req.id)}
                    className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full bg-[#111315] dark:bg-[#ECECEC] hover:opacity-90 text-white dark:text-[#111315] text-xs font-medium transition-all shadow-xs"
                  >
                    <Check className="w-3.5 h-3.5 stroke-[2.5]" />
                    <span>Accept</span>
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </BentoCard>
  );
};
