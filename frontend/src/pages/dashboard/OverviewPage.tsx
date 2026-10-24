import React, { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api/client';
import { useSessionStore } from '@/stores/sessionStore';
import { realtime } from '@/lib/realtime/websocketMock';
import { CaregiverCase, VisitStatus } from '@/types';
import { BentoCard } from '@/components/bento/BentoCard';
import { KpiCard } from '@/components/bento/KpiCard';
import { NextVisitCard } from '@/features/cases/NextVisitCard';
import { PinnedRequestsCard } from '@/features/cases/PinnedRequestsCard';
import { TodaysVisitsList } from '@/features/visits/TodaysVisitsList';
import { TodaysRouteMap } from '@/features/visits/TodaysRouteMap';
import { AreaAlertBanner } from '@/components/layout/AreaAlertBanner';
import { VisitsBarChart } from '@/components/charts/VisitsBarChart';
import { VisitTypesDonut } from '@/components/charts/VisitTypesDonut';
import { CaregiverUrgencyBar } from '@/components/charts/CaregiverUrgencyBar';
import { ResponseTimeBulletChart } from '@/components/charts/ResponseTimeBulletChart';
import { gsapPresets } from '@/lib/motion/presets';
import { RefreshCw } from 'lucide-react';

export const OverviewPage: React.FC = () => {
  const { caregiver } = useSessionStore();
  const queryClient = useQueryClient();

  const { data: metrics, isLoading: metricsLoading, error: metricsError } = useQuery({
    queryKey: ['caregiver_metrics'],
    queryFn: () => api.getMetrics(),
  });

  const { data: requests = [] } = useQuery({
    queryKey: ['caregiver_requests'],
    queryFn: () => api.getRequests(),
  });

  const { data: visits = [] } = useQuery({
    queryKey: ['caregiver_visits'],
    queryFn: () => api.getVisits(),
  });

  const { data: alerts = [] } = useQuery({
    queryKey: ['caregiver_alerts'],
    queryFn: () => api.getAlerts(),
  });

  // Stagger entrance with GSAP on mount
  useEffect(() => {
    gsapPresets.staggerBentoCards('.bento-card');
  }, [requests.length, visits.length]);

  // Realtime subscription for incoming request simulation
  useEffect(() => {
    const unsub = realtime.subscribe('request:incoming', () => {
      queryClient.invalidateQueries({ queryKey: ['caregiver_requests'] });
      queryClient.invalidateQueries({ queryKey: ['caregiver_metrics'] });
    });
    return () => unsub();
  }, [queryClient]);

  // Mutations
  const acceptMutation = useMutation({
    mutationFn: (id: string) => api.acceptRequest(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['caregiver_requests'] });
      queryClient.invalidateQueries({ queryKey: ['caregiver_visits'] });
      queryClient.invalidateQueries({ queryKey: ['caregiver_metrics'] });
    },
  });

  const declineMutation = useMutation({
    mutationFn: (id: string) => api.declineRequest(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['caregiver_requests'] });
      queryClient.invalidateQueries({ queryKey: ['caregiver_metrics'] });
    },
  });

  const updateStatusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: VisitStatus }) =>
      api.updateVisitStatus(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['caregiver_visits'] });
    },
  });

  // Next scheduled active visit
  const nextVisit = visits.find((v) => v.status === 'confirmed' || v.status === 'on_the_way');

  return (
    <div className="space-y-6 pb-12">
      {/* 1. Page Title & Serif Greeting */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-serif italic text-3xl sm:text-4xl lg:text-[42px] font-normal tracking-tight text-[#111315] dark:text-[#ECECEC] leading-tight">
            Good afternoon, {caregiver.name.split(' ')[0]}.
          </h1>
          <p className="text-[13px] text-[#6B7280] dark:text-[#A0A3AB] font-sans mt-1">
            <strong className="text-neutral-900 dark:text-[#ECECEC] font-semibold">
              {requests.length} new patient requests
            </strong>{' '}
            waiting for your review in {caregiver.area}.
          </p>
        </div>

        <button
          onClick={() => {
            queryClient.invalidateQueries({ queryKey: ['caregiver_requests'] });
            queryClient.invalidateQueries({ queryKey: ['caregiver_visits'] });
            queryClient.invalidateQueries({ queryKey: ['caregiver_metrics'] });
          }}
          title="Refresh visits"
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-[12px] font-medium text-neutral-800 dark:text-[#ECECEC] transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {/* 2. Area Alert Banner */}


      {/* 3. New Requests Pinned at Top */}
      {requests.length > 0 && (
        <PinnedRequestsCard
          requests={requests}
          onAccept={(id) => acceptMutation.mutate(id)}
          onDecline={(id) => declineMutation.mutate(id)}
        />
      )}

      {/* 4. KPI Cards Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard
          label="Visits Today"
          value={metrics?.visitsToday ?? 4}
          subtext="2 done, 2 ahead"
          sparklineData={metrics?.sparklines.visitsToday}
        />
        <KpiCard
          label="Requests Waiting"
          value={requests.length}
          delta={{ value: 'Under 60s', trend: 'up' }}
          sparklineData={metrics?.sparklines.requestsWaiting}
        />
        <KpiCard
          label="Avg Response Time"
          value={metrics?.avgResponseTimeSeconds ?? 42}
          unit="sec"
          delta={{ value: '-6s today', trend: 'down' }}
          sparklineData={metrics?.sparklines.avgResponseTime}
        />
        <KpiCard
          label="Visits This Week"
          value={metrics?.visitsThisWeek ?? 28}
          subtext="Mon - Sun"
          sparklineData={metrics?.sparklines.visitsThisWeek}
        />
        <KpiCard
          label="My Rating"
          value={metrics?.myRating ?? 4.95}
          unit="★"
          subtext="142 patient reviews"
          sparklineData={metrics?.sparklines.rating}
        />
      </div>

      {/* 5. Main Bento: Next Visit Card + Route Map */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5">
          <NextVisitCard visit={nextVisit} />
        </div>
        <div className="lg:col-span-7">
          <TodaysRouteMap visits={visits} />
        </div>
      </div>

      {/* 6. Today's Visit List & Urgency Mix */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <TodaysVisitsList
            visits={visits}
            onUpdateStatus={(id, status) => updateStatusMutation.mutate({ id, status })}
          />
        </div>
        <div className="lg:col-span-5">
          <BentoCard
            title="Urgency Mix"
            subtitle="Triage urgency levels of assigned patients"
          >
            <CaregiverUrgencyBar
              data={metrics?.urgencyMix ?? []}
              loading={metricsLoading}
              error={metricsError}
            />
          </BentoCard>
        </div>
      </div>

      {/* 7. Analytics Bento: Visits per day bar, Visit types donut, Response time bullet */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <BentoCard
          title="Visits per Day"
          subtitle="This week's daily distribution"
        >
          <VisitsBarChart
            data={metrics?.dailyVisits ?? []}
            loading={metricsLoading}
            error={metricsError}
          />
        </BentoCard>

        <BentoCard
          title="Visit Types"
          subtitle="Care specialties performed this month"
        >
          <VisitTypesDonut
            data={metrics?.visitTypes ?? []}
            loading={metricsLoading}
            error={metricsError}
          />
        </BentoCard>

        <BentoCard
          title="Response Time Benchmark"
          subtitle="Accept speed against 60-second national SLA"
        >
          <ResponseTimeBulletChart
            currentSeconds={metrics?.avgResponseTimeSeconds ?? 42}
            targetSeconds={60}
            loading={metricsLoading}
            error={metricsError}
          />
        </BentoCard>
      </div>
    </div>
  );
};

export default OverviewPage;
