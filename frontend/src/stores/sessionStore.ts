import { create } from 'zustand';

interface CaregiverSession {
  id: string;
  name: string;
  role: string;
  qualification: string;
  city: string;
  area: string;
  isAvailableNow: boolean;
}

interface SessionStoreState {
  caregiver: CaregiverSession;
  toggleAvailability: () => void;
  isOnline: boolean;
  setIsOnline: (status: boolean) => void;
}

export const useSessionStore = create<SessionStoreState>((set) => ({
  caregiver: {
    id: 'cg-sunita-sharma',
    name: 'Sunita Sharma',
    role: 'Staff Nurse (GNM)',
    qualification: 'Certified ICU & Surgical Drain Attendant',
    city: 'Lucknow',
    area: 'Gomti Nagar Extension',
    isAvailableNow: true,
  },
  toggleAvailability: () =>
    set((state) => ({
      caregiver: {
        ...state.caregiver,
        isAvailableNow: !state.caregiver.isAvailableNow,
      },
    })),
  isOnline: true,
  setIsOnline: (status) => set({ isOnline: status }),
}));
