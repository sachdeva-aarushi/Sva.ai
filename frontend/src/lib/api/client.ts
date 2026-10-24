import {
  CaregiverProfile,
  CaregiverCase,
  CaregiverVisit,
  AreaAlert,
  CaregiverDashboardMetrics,
  VisitStatus,
} from '@/types';
import {
  SEED_CAREGIVER_PROFILE,
  SEED_AREA_ALERT,
  SEED_METRICS,
  SEED_NEW_REQUESTS,
  SEED_TODAYS_VISITS,
} from '@/mocks/seedData';

let localProfile = { ...SEED_CAREGIVER_PROFILE };
let localRequests: CaregiverCase[] = [...SEED_NEW_REQUESTS];
let localVisits: CaregiverVisit[] = [...SEED_TODAYS_VISITS];
let localAlerts: AreaAlert[] = [{ ...SEED_AREA_ALERT }];

async function fetchWithFallback<T>(url: string, options?: RequestInit, fallbackData?: T): Promise<T> {
  try {
    const res = await fetch(url, options);
    if (!res.ok) {
      if (fallbackData !== undefined) return fallbackData;
      throw new Error(`HTTP ${res.status}: ${res.statusText}`);
    }
    return await res.json();
  } catch (err) {
    if (fallbackData !== undefined) return fallbackData;
    throw err;
  }
}

export const api = {
  async getProfile(): Promise<CaregiverProfile> {
    return fetchWithFallback<CaregiverProfile>('/api/caregiver/profile', undefined, localProfile);
  },

  async getMetrics(): Promise<CaregiverDashboardMetrics> {
    return fetchWithFallback<CaregiverDashboardMetrics>('/api/caregiver/metrics', undefined, SEED_METRICS);
  },

  async getRequests(): Promise<CaregiverCase[]> {
    return fetchWithFallback<CaregiverCase[]>('/api/caregiver/requests', undefined, localRequests);
  },

  async acceptRequest(id: string): Promise<CaregiverVisit> {
    const reqIndex = localRequests.findIndex((r) => r.id === id);
    if (reqIndex !== -1) {
      const acceptedReq = localRequests[reqIndex];
      localRequests = localRequests.filter((r) => r.id !== id);

      const newVisit: CaregiverVisit = {
        id: `v-${Date.now().toString().slice(-4)}`,
        caseId: acceptedReq.id,
        patientName: acceptedReq.patientName,
        patientAge: acceptedReq.patientAge,
        phone: acceptedReq.phone,
        address: acceptedReq.address,
        area: acceptedReq.area,
        city: acceptedReq.city,
        scheduledTime: acceptedReq.scheduledTime,
        status: 'confirmed',
        careType: acceptedReq.triage.careType,
        priceInr: acceptedReq.priceInr,
        distanceKm: acceptedReq.distanceKm,
        lat: acceptedReq.lat,
        lng: acceptedReq.lng,
        orderIndex: localVisits.length + 1,
      };
      localVisits = [...localVisits, newVisit];
      return newVisit;
    }
    throw new Error('Request not found');
  },

  async declineRequest(id: string, reason?: string): Promise<boolean> {
    localRequests = localRequests.filter((r) => r.id !== id);
    return true;
  },

  async getVisits(): Promise<CaregiverVisit[]> {
    return fetchWithFallback<CaregiverVisit[]>('/api/caregiver/visits', undefined, localVisits);
  },

  async updateVisitStatus(id: string, status: VisitStatus, note?: string): Promise<CaregiverVisit> {
    const index = localVisits.findIndex((v) => v.id === id);
    if (index !== -1) {
      localVisits[index] = {
        ...localVisits[index],
        status,
        notes: note ? `${localVisits[index].notes ? localVisits[index].notes + ' ' : ''}${note}` : localVisits[index].notes,
      };
      return localVisits[index];
    }
    throw new Error('Visit not found');
  },

  async getAlerts(): Promise<AreaAlert[]> {
    return fetchWithFallback<AreaAlert[]>('/api/caregiver/alerts', undefined, localAlerts);
  },

  async acknowledgeAlert(id: string): Promise<AreaAlert> {
    const index = localAlerts.findIndex((a) => a.id === id);
    if (index !== -1) {
      localAlerts[index] = { ...localAlerts[index], acknowledged: true };
    }
    return localAlerts[index] || localAlerts[0];
  },
};
