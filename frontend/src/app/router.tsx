import React, { lazy, Suspense } from 'react';
import { createBrowserRouter, Navigate } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';

const LandingPage = lazy(() => import('@/pages/landing/LandingPage'));
const OverviewPage = lazy(() => import('@/pages/dashboard/OverviewPage').then(m => ({ default: m.OverviewPage })));
const CasesPage = lazy(() => import('@/pages/cases/CasesPage'));
const CaseDetailPage = lazy(() => import('@/pages/cases/CaseDetailPage'));
const VisitsPage = lazy(() => import('@/pages/visits/VisitsPage'));
const AvailabilityPage = lazy(() => import('@/pages/availability/AvailabilityPage'));
const AlertsPage = lazy(() => import('@/pages/alerts/AlertsPage'));
const ProfilePage = lazy(() => import('@/pages/profile/ProfilePage'));
const SettingsPage = lazy(() => import('@/pages/settings/SettingsPage'));

const PageLoader: React.FC = () => (
  <div className="w-full min-h-[400px] flex items-center justify-center">
    <div className="w-8 h-8 rounded-full border-2 border-neutral-300 border-t-neutral-900 dark:border-t-white animate-spin" />
  </div>
);

export const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <Suspense fallback={<PageLoader />}>
        <LandingPage />
      </Suspense>
    ),
  },
  {
    element: <AppShell />,
    children: [
      {
        path: 'dashboard',
        element: (
          <Suspense fallback={<PageLoader />}>
            <OverviewPage />
          </Suspense>
        ),
      },
      {
        path: 'cases',
        element: (
          <Suspense fallback={<PageLoader />}>
            <CasesPage />
          </Suspense>
        ),
      },
      {
        path: 'cases/:id',
        element: (
          <Suspense fallback={<PageLoader />}>
            <CaseDetailPage />
          </Suspense>
        ),
      },
      {
        path: 'visits',
        element: (
          <Suspense fallback={<PageLoader />}>
            <VisitsPage />
          </Suspense>
        ),
      },
      {
        path: 'availability',
        element: (
          <Suspense fallback={<PageLoader />}>
            <AvailabilityPage />
          </Suspense>
        ),
      },
      {
        path: 'alerts',
        element: (
          <Suspense fallback={<PageLoader />}>
            <AlertsPage />
          </Suspense>
        ),
      },
      {
        path: 'profile',
        element: (
          <Suspense fallback={<PageLoader />}>
            <ProfilePage />
          </Suspense>
        ),
      },
      {
        path: 'settings',
        element: (
          <Suspense fallback={<PageLoader />}>
            <SettingsPage />
          </Suspense>
        ),
      },
    ],
  },
  {
    path: '*',
    element: <Navigate to="/" replace />,
  },
]);
