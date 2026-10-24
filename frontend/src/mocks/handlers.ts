import { http, HttpResponse } from 'msw';
import {
  SEED_CAREGIVER_PROFILE,
  SEED_AREA_ALERT,
  SEED_METRICS,
  SEED_NEW_REQUESTS,
  SEED_TODAYS_VISITS,
} from './seedData';
import { CaregiverCase, CaregiverVisit, AreaAlert, VisitStatus } from '@/types';

let profile = { ...SEED_CAREGIVER_PROFILE };
let newRequests: CaregiverCase[] = [...SEED_NEW_REQUESTS];
let visits: CaregiverVisit[] = [...SEED_TODAYS_VISITS];
let alert: AreaAlert = { ...SEED_AREA_ALERT };

export const handlers = [
  // 1. Profile
  http.get('/api/caregiver/profile', () => {
    return HttpResponse.json(profile);
  }),

  // 2. Metrics
  http.get('/api/caregiver/metrics', () => {
    return HttpResponse.json(SEED_METRICS);
  }),

  // 3. Matched Requests
  http.get('/api/caregiver/requests', () => {
    return HttpResponse.json(newRequests);
  }),

  http.post('/api/caregiver/requests/:id/accept', ({ params }) => {
    const { id } = params;
    const reqIndex = newRequests.findIndex((r) => r.id === id);
    if (reqIndex !== -1) {
      const acceptedReq = newRequests[reqIndex];
      newRequests = newRequests.filter((r) => r.id !== id);

      // Add to visits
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
        orderIndex: visits.length + 1,
      };
      visits = [...visits, newVisit];
      return HttpResponse.json({ success: true, visit: newVisit });
    }
    return new HttpResponse(JSON.stringify({ error: 'Request not found' }), { status: 404 });
  }),

  http.post('/api/caregiver/requests/:id/decline', async ({ params, request }) => {
    const { id } = params;
    const body = (await request.json().catch(() => ({}))) as { reason?: string };
    const reqIndex = newRequests.findIndex((r) => r.id === id);
    if (reqIndex !== -1) {
      newRequests = newRequests.filter((r) => r.id !== id);
      return HttpResponse.json({ success: true, declinedId: id, reason: body.reason });
    }
    return new HttpResponse(JSON.stringify({ error: 'Request not found' }), { status: 404 });
  }),

  // 4. Visits
  http.get('/api/caregiver/visits', () => {
    return HttpResponse.json(visits);
  }),

  http.post('/api/caregiver/visits/:id/status', async ({ params, request }) => {
    const { id } = params;
    const body = (await request.json()) as { status: VisitStatus; note?: string };
    const vIndex = visits.findIndex((v) => v.id === id);
    if (vIndex !== -1) {
      visits[vIndex] = {
        ...visits[vIndex],
        status: body.status,
        notes: body.note ? `${visits[vIndex].notes ? visits[vIndex].notes + ' ' : ''}${body.note}` : visits[vIndex].notes,
      };
      return HttpResponse.json({ success: true, visit: visits[vIndex] });
    }
    return new HttpResponse(JSON.stringify({ error: 'Visit not found' }), { status: 404 });
  }),

  // 5. Area Alerts
  http.get('/api/caregiver/alerts', () => {
    return HttpResponse.json([alert]);
  }),

  http.post('/api/caregiver/alerts/:id/ack', ({ params }) => {
    if (alert.id === params.id) {
      alert = { ...alert, acknowledged: true };
    }
    return HttpResponse.json({ success: true, alert });
  }),
];
