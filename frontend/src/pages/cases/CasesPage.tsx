import React from 'react';
import { BentoCard } from '@/components/bento/BentoCard';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api/client';
import { PinnedRequestsCard } from '@/features/cases/PinnedRequestsCard';

export const CasesPage: React.FC = () => {
  const { data: requests = [] } = useQuery({
    queryKey: ['caregiver_requests'],
    queryFn: () => api.getRequests(),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
          My Cases
        </h1>
        <p className="text-sm text-neutral-500 dark:text-[#A0A3AB] mt-1">
          Patient requests matched to your clinical skills, language, and service area.
        </p>
      </div>

      <PinnedRequestsCard
        requests={requests}
        onAccept={(id) => api.acceptRequest(id)}
        onDecline={(id) => api.declineRequest(id)}
      />
    </div>
  );
};

export default CasesPage;
