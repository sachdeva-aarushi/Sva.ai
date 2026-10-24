import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { CONFIG } from '../lib/constants/config';
import { supabase } from '../lib/supabase';
import { SEEDED_USER } from '../lib/mocks/data';

interface UserSession {
  id: string;
  email: string;
  token?: string;
}

interface AuthState {
  session: UserSession | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  signIn: (email: string, password?: string) => Promise<{ error?: string }>;
  signUp: (email: string, password?: string) => Promise<{ error?: string }>;
  signOut: () => Promise<void>;
  checkSession: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      session: null,
      isAuthenticated: false,
      isLoading: false,

      signIn: async (email: string, password?: string) => {
        set({ isLoading: true });
        if (CONFIG.USE_MOCKS) {
          const mockSession = { id: SEEDED_USER.id, email: email || SEEDED_USER.email, token: 'mock-jwt-token' };
          set({ session: mockSession, isAuthenticated: true, isLoading: false });
          return {};
        }

        try {
          const { data, error } = await supabase.auth.signInWithPassword({
            email,
            password: password || 'temporaryPassword123',
          });
          if (error) {
            set({ isLoading: false });
            return { error: error.message };
          }
          if (data.session) {
            set({
              session: {
                id: data.session.user.id,
                email: data.session.user.email || '',
                token: data.session.access_token,
              },
              isAuthenticated: true,
              isLoading: false,
            });
            return {};
          }
          set({ isLoading: false });
          return { error: 'Unable to start session.' };
        } catch (err: any) {
          set({ isLoading: false });
          return { error: err.message || 'Network error.' };
        }
      },

      signUp: async (email: string, password?: string) => {
        set({ isLoading: true });
        if (CONFIG.USE_MOCKS) {
          const mockSession = { id: 'usr_' + Date.now(), email, token: 'mock-jwt-token' };
          set({ session: mockSession, isAuthenticated: true, isLoading: false });
          return {};
        }

        try {
          const { data, error } = await supabase.auth.signUp({
            email,
            password: password || 'temporaryPassword123',
          });
          if (error) {
            set({ isLoading: false });
            return { error: error.message };
          }
          if (data.user) {
            set({
              session: {
                id: data.user.id,
                email: data.user.email || '',
                token: data.session?.access_token,
              },
              isAuthenticated: true,
              isLoading: false,
            });
            return {};
          }
          set({ isLoading: false });
          return { error: 'Sign up failed.' };
        } catch (err: any) {
          set({ isLoading: false });
          return { error: err.message || 'Network error.' };
        }
      },

      signOut: async () => {
        if (!CONFIG.USE_MOCKS) {
          try {
            await supabase.auth.signOut();
          } catch {}
        }
        set({ session: null, isAuthenticated: false });
      },

      checkSession: async () => {
        if (CONFIG.USE_MOCKS) {
          return;
        }
        try {
          const { data } = await supabase.auth.getSession();
          if (data.session) {
            set({
              session: {
                id: data.session.user.id,
                email: data.session.user.email || '',
                token: data.session.access_token,
              },
              isAuthenticated: true,
            });
          } else {
            set({ session: null, isAuthenticated: false });
          }
        } catch {
          set({ session: null, isAuthenticated: false });
        }
      },
    }),
    {
      name: 'sva-auth-storage',
      storage: createJSONStorage(() => AsyncStorage),
    }
  )
);
