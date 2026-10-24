import React from 'react';
import { BentoCard } from '@/components/bento/BentoCard';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api/client';
import { AreaAlertBanner } from '@/components/layout/AreaAlertBanner';

export const AlertsPage: React.FC = () => {
  const { data: alerts = [], refetch } = useQuery({
    queryKey: ['caregiver_alerts'],
    queryFn: () => api.getAlerts(),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
          Area Outbreak Alerts
        </h1>
        <p className="text-sm text-neutral-500 dark:text-[#A0A3AB] mt-1">
          Local disease alerts, active clinical advisories, and triage precautions in your district.
        </p>
      </div>

      {alerts.map((alert) => (
        <AreaAlertBanner key={alert.id} alert={alert} onAcknowledge={() => refetch()} />
      ))}

      <BentoCard title="Epidemiological Advisory Feed" subtitle="UP State Integrated Disease Surveillance">
        <div className="space-y-3 text-xs text-neutral-600 dark:text-[#A0A3AB]">
          <div className="p-3.5 rounded-2xl bg-neutral-50 dark:bg-[#242528] border border-neutral-200 dark:border-[#38393E]">
            <span className="font-mono text-neutral-500">Gorakhpur & East Lucknow Vector Advisory</span>
            <p className="mt-1 font-medium text-neutral-900 dark:text-[#ECECEC]">
              Ensure proper tourniquet hygiene and check platelet count trends in all acute fever home visits.
            </p>
          </div>
        </div>
      </BentoCard>
    </div>
  );
};

export default AlertsPage;
