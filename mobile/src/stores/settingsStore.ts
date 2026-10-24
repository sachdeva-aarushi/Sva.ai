import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import AsyncStorage from '@react-native-async-storage/async-storage';
import i18n from '../lib/i18n';

export type ThemePreference = 'system' | 'light' | 'dark';

interface SettingsState {
  theme: ThemePreference;
  largeText: boolean;
  language: 'en' | 'hi';
  notifications: boolean;
  setTheme: (theme: ThemePreference) => void;
  setLargeText: (enabled: boolean) => void;
  setLanguage: (lang: 'en' | 'hi') => void;
  setNotifications: (enabled: boolean) => void;
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      theme: 'system',
      largeText: false,
      language: 'en',
      notifications: true,
      setTheme: (theme) => set({ theme }),
      setLargeText: (largeText) => set({ largeText }),
      setLanguage: (lang) => {
        i18n.changeLanguage(lang);
        set({ language: lang });
      },
      setNotifications: (notifications) => set({ notifications }),
    }),
    {
      name: 'sva-settings-storage',
      storage: createJSONStorage(() => AsyncStorage),
    }
  )
);
