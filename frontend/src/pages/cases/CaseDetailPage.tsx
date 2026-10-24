import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { BentoCard } from '@/components/bento/BentoCard';
import { getUrgencyBadgeClasses } from '@/lib/utils';
import { SEED_NEW_REQUESTS } from '@/mocks/seedData';
import { ArrowLeft, Phone, MapPin, Check, AlertOctagon } from 'lucide-react';
import { useEmergencyStore } from '@/stores/emergencyStore';

export const CaseDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { openUrgentAlert } = useEmergencyStore();
  const currentCase = SEED_NEW_REQUESTS.find((c) => c.id === id) || SEED_NEW_REQUESTS[0];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link
            to="/cases"
            className="p-2 rounded-full border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-serif italic text-2xl sm:text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
                {currentCase.patientName}
              </h1>
              <span
                className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold uppercase ${getUrgencyBadgeClasses(
                  currentCase.triage.urgency
                )}`}
              >
                {currentCase.triage.urgency}
              </span>
            </div>
            <p className="text-xs text-neutral-500 font-mono mt-0.5">
              {currentCase.caseNumber} • {currentCase.distanceKm} km away • Fee ₹{currentCase.priceInr}
            </p>
          </div>
        </div>

        <button
          onClick={() => openUrgentAlert({ patientName: currentCase.patientName, address: currentCase.address })}
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full border border-red-300 bg-red-50 text-red-700 text-xs font-medium"
        >
          <AlertOctagon className="w-3.5 h-3.5" />
          <span>Raise emergency</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Pane 1: Patient and Request */}
        <BentoCard className="lg:col-span-4" title="Patient & Request" subtitle={currentCase.address}>
          <div className="space-y-3">
            <div className="flex flex-wrap gap-1.5">
              {currentCase.symptoms.map((s) => (
                <span key={s.id} className="px-2.5 py-1 rounded-full text-xs border border-neutral-300 dark:border-[#38393E]">
                  {s.name} ({s.severity})
                </span>
              ))}
            </div>
            <div className="text-xs text-neutral-600 dark:text-[#A0A3AB] pt-2">
              <strong>Scheduled Slot:</strong> {currentCase.scheduledTime}
            </div>
            <div className="text-xs text-neutral-600 dark:text-[#A0A3AB]">
              <strong>Phone:</strong> {currentCase.phone}
            </div>
          </div>
        </BentoCard>

        {/* Pane 2: Triage Result */}
        <BentoCard className="lg:col-span-4" title="Triage Result" subtitle="Clinical classification">
          <div className="space-y-3 text-xs">
            <div className="font-semibold text-sm text-neutral-900 dark:text-[#ECECEC]">
              {currentCase.triage.careType}
            </div>
            <p className="text-neutral-600 dark:text-[#A0A3AB] leading-relaxed">
              {currentCase.triage.reasoning}
            </p>
            {currentCase.triage.redFlags.length > 0 && (
              <div className="p-2.5 rounded-xl bg-neutral-100 dark:bg-[#38393E] font-medium text-neutral-900 dark:text-[#ECECEC]">
                Red Flags: {currentCase.triage.redFlags.join(', ')}
              </div>
            )}
          </div>
        </BentoCard>

        {/* Pane 3: Match Reason & Score */}
        <BentoCard className="lg:col-span-4" title="Match Reasoning" subtitle="Why this case came to you">
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full border-2 border-neutral-900 dark:border-[#ECECEC] flex items-center justify-center font-serif italic text-lg font-bold">
                {currentCase.match.score}%
              </div>
              <p className="text-xs text-neutral-600 dark:text-[#A0A3AB]">
                {currentCase.match.reason}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-2 p-3 bg-neutral-50 dark:bg-[#242528] rounded-xl text-[11px] font-mono">
              <div>Skill (35%): {(currentCase.match.scoreBreakdown.skill * 100).toFixed(0)}</div>
              <div>Dist (25%): {(currentCase.match.scoreBreakdown.distance * 100).toFixed(0)}</div>
              <div>Avail (20%): {(currentCase.match.scoreBreakdown.availability * 100).toFixed(0)}</div>
              <div>Rating (10%): {(currentCase.match.scoreBreakdown.rating * 100).toFixed(0)}</div>
            </div>
          </div>
        </BentoCard>
      </div>
    </div>
  );
};

export default CaseDetailPage;
