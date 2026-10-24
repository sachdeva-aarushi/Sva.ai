import { create } from 'zustand';

export interface UrgentAlertData {
  caseId?: string;
  patientName: string;
  patientPhone: string;
  address: string;
  city: string;
  nearestHospital: {
    name: string;
    distanceKm: number;
    mapUrl: string;
    emergencyContact: string;
  };
  familyContact: {
    name: string;
    relation: string;
    phone: string;
  };
  redFlags: string[];
  reason: string;
}

interface EmergencyStoreState {
  isActive: boolean;
  data: UrgentAlertData | null;
  openUrgentAlert: (data?: Partial<UrgentAlertData>) => void;
  dismissUrgentAlert: () => void;
}

const DEFAULT_ALERT: UrgentAlertData = {
  patientName: 'Ramprasad Pandey',
  patientPhone: '+91 98390 12845',
  address: 'Civil Lines, Near Medical College',
  city: 'Gorakhpur, UP',
  nearestHospital: {
    name: 'BRD Medical College & Emergency Hospital',
    distanceKm: 3.4,
    mapUrl: 'https://maps.google.com/?q=BRD+Medical+College+Gorakhpur',
    emergencyContact: '108',
  },
  familyContact: {
    name: 'Sunil Pandey',
    relation: 'Son',
    phone: '+91 94150 99821',
  },
  redFlags: ['SpO2 84%', 'Acute breathlessness', 'Chest tightness on exertion'],
  reason: 'Immediate clinical risk: acute respiratory deterioration with hypoxemia.',
};

export const useEmergencyStore = create<EmergencyStoreState>((set) => ({
  isActive: false,
  data: null,
  openUrgentAlert: (customData) =>
    set(() => ({
      isActive: true,
      data: { ...DEFAULT_ALERT, ...customData },
    })),
  dismissUrgentAlert: () =>
    set(() => ({
      isActive: false,
      data: null,
    })),
}));
