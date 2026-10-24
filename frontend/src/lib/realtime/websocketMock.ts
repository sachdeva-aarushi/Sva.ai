import { CaregiverCase } from '@/types';

type EventCallback = (data: unknown) => void;

class MockWebSocketClient {
  private listeners: Map<string, Set<EventCallback>> = new Map();
  private isConnected: boolean = true;
  private intervalId: NodeJS.Timeout | null = null;

  constructor() {
    this.startMockHeartbeat();
  }

  public subscribe(event: string, callback: EventCallback): () => void {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event)!.add(callback);

    return () => {
      this.listeners.get(event)?.delete(callback);
    };
  }

  public emit(event: string, data: unknown) {
    const callbacks = this.listeners.get(event);
    if (callbacks) {
      callbacks.forEach((cb) => cb(data));
    }
  }

  public simulateNewRequest(): CaregiverCase {
    const randomId = Math.floor(1000 + Math.random() * 9000);
    const newCase: CaregiverCase = {
      id: `case-up-${randomId}`,
      caseNumber: `SVA-UP-${randomId}`,
      patientName: 'Kusum Lata Dixit',
      patientAge: 68,
      patientGender: 'female',
      phone: '+91 94500 81290',
      address: 'Flat 201, Riverview Enclave, Gomti Nagar',
      area: 'Gomti Nagar Extension',
      city: 'Lucknow',
      lat: 26.855,
      lng: 80.994,
      distanceKm: 1.8,
      scheduledTime: 'Today, 04:45 pm',
      status: 'matched',
      symptoms: [
        { id: 's-91', name: 'Post-Chemo Dehydration', severity: 'moderate', duration: 'Since morning' },
        { id: 's-92', name: 'Prescribed IV Saline Infusion', severity: 'moderate' },
      ],
      triage: {
        careType: 'IV Cannulation & Infusion',
        urgency: 'same-day',
        redFlags: [],
        reasoning: 'Oncologist prescribed 500ml normal saline infusion at home. Clean peripheral venous access required.',
        confidence: 0.95,
      },
      match: {
        score: 95,
        scoreBreakdown: {
          skill: 0.35,
          distance: 0.25,
          availability: 0.18,
          language: 0.10,
          rating: 0.07,
        },
        reason: 'Certified in IV infusion; only 1.8 km away from patient residence.',
      },
      transcript: [
        {
          id: 't-91',
          speaker: 'patient',
          original: 'Bahu bol rahi hai drip lagani hai doctor ke parche pe likha hai.',
          english: 'Daughter-in-law mentioned IV drip needs to be set up as prescribed by doctor.',
          timestamp: 'Just now',
        },
      ],
      slaSecondsRemaining: 60,
      priceInr: 800,
      createdAt: new Date().toISOString(),
      pastSimilarCasesCount: 22,
    };

    this.emit('request:incoming', newCase);
    this.emit('alert:urgent', {
      type: 'NEW_REQUEST',
      message: `New request: ${newCase.triage.careType} for ${newCase.patientName} (${newCase.distanceKm} km away)`,
      case: newCase,
    });
    return newCase;
  }

  private startMockHeartbeat() {
    if (typeof window !== 'undefined') {
      this.intervalId = setInterval(() => {
        if (this.isConnected) {
          this.emit('system:ping', { timestamp: Date.now() });
        }
      }, 15000);
    }
  }

  public disconnect() {
    this.isConnected = false;
    if (this.intervalId) clearInterval(this.intervalId);
  }
}

export const realtime = new MockWebSocketClient();
