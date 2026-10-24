import React from 'react';
import { BentoCard } from '@/components/bento/BentoCard';
import { useSessionStore } from '@/stores/sessionStore';
import { SEED_CAREGIVER_PROFILE } from '@/mocks/seedData';
import { CheckCircle2, Star, ShieldCheck, Award } from 'lucide-react';

export const ProfilePage: React.FC = () => {
  const { caregiver } = useSessionStore();
  const profile = SEED_CAREGIVER_PROFILE;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
          My Profile & Credentials
        </h1>
        <p className="text-sm text-neutral-500 dark:text-[#A0A3AB] mt-1">
          Verified nurse qualifications, clinical skills, ratings, and performance stats.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <BentoCard title="Completed Visits">
          <div className="font-serif italic text-4xl">{profile.visitsCompletedCount}</div>
          <p className="text-xs text-neutral-500 mt-1">100% verified visits in Lucknow</p>
        </BentoCard>

        <BentoCard title="Patient Rating">
          <div className="font-serif italic text-4xl flex items-baseline gap-1">
            <span>{profile.rating}</span>
            <span className="text-base font-sans">★</span>
          </div>
          <p className="text-xs text-neutral-500 mt-1">{profile.reviewCount} verified reviews</p>
        </BentoCard>

        <BentoCard title="On-Time Arrival">
          <div className="font-serif italic text-4xl">{profile.onTimeRatePct}%</div>
          <p className="text-xs text-neutral-500 mt-1">Average 42s accept speed</p>
        </BentoCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <BentoCard className="lg:col-span-6" title="Verified Credentials" subtitle="Hospital and nursing council registration">
          <div className="space-y-3 text-xs">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-neutral-900 dark:text-white" />
              <span className="font-medium text-neutral-900 dark:text-[#ECECEC]">{profile.qualification}</span>
            </div>
            <div className="p-3 bg-neutral-50 dark:bg-[#242528] rounded-xl font-mono text-[11px] text-neutral-600 dark:text-[#A0A3AB]">
              UP State Medical Faculty Reg: #UP-GNM-91823-A (Active)
            </div>
          </div>
        </BentoCard>

        <BentoCard className="lg:col-span-6" title="Verified Skills" subtitle="Active clinical specializations">
          <div className="flex flex-wrap gap-2">
            {profile.skills.map((skill) => (
              <span
                key={skill}
                className="px-3 py-1.5 rounded-full text-xs font-medium border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30]"
              >
                {skill}
              </span>
            ))}
          </div>
        </BentoCard>
      </div>
    </div>
  );
};

export default ProfilePage;
