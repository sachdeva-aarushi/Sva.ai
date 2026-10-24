import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { EmergencyContact, Medication, UserProfile } from '../types';
import { CONFIG } from '../lib/constants/config';
import { supabase } from '../lib/supabase';
import { useAuthStore } from './authStore';

interface OnboardingDetails {
  fullName: string;
  age: string;
  gender: string;
  city: string;
  preferredLanguage: 'en' | 'hi';
}

interface OnboardingState {
  isOnboarded: boolean;
  details: OnboardingDetails;
  contacts: EmergencyContact[];
  hasConfirmedContactPermission: boolean;
  healthIssues: string[];
  otherHealthIssue: string;
  medications: Medication[];
  consentTimestamp: string | null;

  setDetails: (details: Partial<OnboardingDetails>) => void;
  setContacts: (contacts: EmergencyContact[]) => void;
  addContact: (contact: Omit<EmergencyContact, 'id'>) => void;
  updateContact: (id: string, contact: Partial<EmergencyContact>) => void;
  deleteContact: (id: string) => void;
  setPrimaryContact: (id: string) => void;
  setHasConfirmedContactPermission: (val: boolean) => void;
  toggleHealthIssue: (issue: string) => void;
  setOtherHealthIssue: (val: string) => void;
  addMedication: (med: Omit<Medication, 'id'>) => void;
  updateMedication: (id: string, med: Partial<Medication>) => void;
  deleteMedication: (id: string) => void;
  finishOnboarding: () => Promise<{ success: boolean; error?: string }>;
  resetOnboarding: () => void;
}

export const useOnboardingStore = create<OnboardingState>()(
  persist(
    (set, get) => ({
      isOnboarded: false,
      details: {
        fullName: '',
        age: '',
        gender: '',
        city: '',
        preferredLanguage: 'en',
      },
      contacts: [],
      hasConfirmedContactPermission: false,
      healthIssues: [],
      otherHealthIssue: '',
      medications: [],
      consentTimestamp: null,

      setDetails: (partial) => set((s) => ({ details: { ...s.details, ...partial } })),
      setContacts: (contacts) => set({ contacts }),

      addContact: (contact) => {
        const id = 'cnt_' + Date.now();
        const isFirst = get().contacts.length === 0;
        set((s) => ({
          contacts: [...s.contacts, { ...contact, id, isPrimary: isFirst || contact.isPrimary }],
        }));
      },

      updateContact: (id, partial) => {
        set((s) => ({
          contacts: s.contacts.map((c) => (c.id === id ? { ...c, ...partial } : c)),
        }));
      },

      deleteContact: (id) => {
        set((s) => {
          const remaining = s.contacts.filter((c) => c.id !== id);
          if (remaining.length > 0 && !remaining.some((c) => c.isPrimary)) {
            remaining[0].isPrimary = true;
          }
          return { contacts: remaining };
        });
      },

      setPrimaryContact: (id) => {
        set((s) => ({
          contacts: s.contacts.map((c) => ({
            ...c,
            isPrimary: c.id === id,
          })),
        }));
      },

      setHasConfirmedContactPermission: (val) => set({ hasConfirmedContactPermission: val }),

      toggleHealthIssue: (issue) => {
        set((s) => {
          if (issue === 'none') {
            return { healthIssues: ['none'] };
          }
          const filtered = s.healthIssues.filter((i) => i !== 'none');
          if (filtered.includes(issue)) {
            return { healthIssues: filtered.filter((i) => i !== issue) };
          }
          return { healthIssues: [...filtered, issue] };
        });
      },

      setOtherHealthIssue: (val) => set({ otherHealthIssue: val }),

      addMedication: (med) => {
        const id = 'med_' + Date.now();
        set((s) => ({ medications: [...s.medications, { ...med, id }] }));
      },

      updateMedication: (id, partial) => {
        set((s) => ({
          medications: s.medications.map((m) => (m.id === id ? { ...m, ...partial } : m)),
        }));
      },

      deleteMedication: (id) => {
        set((s) => ({
          medications: s.medications.filter((m) => m.id !== id),
        }));
      },

      finishOnboarding: async () => {
        const timestamp = new Date().toISOString();
        const user = useAuthStore.getState().session;
        const userId = user?.id || 'usr_local';

        if (!CONFIG.USE_MOCKS && user?.id) {
          try {
            const state = get();
            // 1. Users table
            await supabase.from('users').upsert({
              id: userId,
              full_name: state.details.fullName,
              age: parseInt(state.details.age, 10) || null,
              gender: state.details.gender,
              city: state.details.city,
              preferred_language: state.details.preferredLanguage,
              updated_at: timestamp,
            });

            // 2. Emergency contacts
            if (state.contacts.length > 0) {
              const contactsPayload = state.contacts.map((c) => ({
                user_id: userId,
                name: c.name,
                phone: c.phone,
                relation: c.relation,
                is_primary: c.isPrimary,
              }));
              await supabase.from('emergency_contacts').upsert(contactsPayload);
            }

            // 3. Health conditions
            const allConditions = [...state.healthIssues];
            if (state.otherHealthIssue.trim()) {
              allConditions.push(state.otherHealthIssue.trim());
            }
            if (allConditions.length > 0) {
              const condPayload = allConditions.map((cond) => ({
                user_id: userId,
                condition_name: cond,
              }));
              await supabase.from('health_conditions').upsert(condPayload);
            }

            // 4. Medications
            if (state.medications.length > 0) {
              const medsPayload = state.medications.map((m) => ({
                user_id: userId,
                name: m.name,
                dose: m.dose,
                frequency: m.frequency,
              }));
              await supabase.from('medications').upsert(medsPayload);
            }

            // 5. Consents
            await supabase.from('consents').insert({
              user_id: userId,
              agreed: true,
              timestamp,
              policy_version: 'v1.0',
            });
          } catch (err: any) {
            console.warn('Supabase onboarding sync error:', err.message);
          }
        }

        set({
          consentTimestamp: timestamp,
          isOnboarded: true,
        });
        return { success: true };
      },

      resetOnboarding: () => {
        set({
          isOnboarded: false,
          details: { fullName: '', age: '', gender: '', city: '', preferredLanguage: 'en' },
          contacts: [],
          hasConfirmedContactPermission: false,
          healthIssues: [],
          otherHealthIssue: '',
          medications: [],
          consentTimestamp: null,
        });
      },
    }),
    {
      name: 'sva-onboarding-storage',
      storage: createJSONStorage(() => AsyncStorage),
    }
  )
);
