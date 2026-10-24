import React from 'react';
import { BentoCard } from '@/components/bento/BentoCard';
import { useThemeStore } from '@/stores/themeStore';
import { useUiStore } from '@/stores/uiStore';
import { useSessionStore } from '@/stores/sessionStore';
import { useTranslation } from 'react-i18next';

export const SettingsPage: React.FC = () => {
  const { theme, toggleTheme } = useThemeStore();
  const { largeText, toggleLargeText } = useUiStore();
  const { caregiver } = useSessionStore();
  const { i18n } = useTranslation();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif italic text-3xl font-normal text-neutral-900 dark:text-[#ECECEC]">
          Settings
        </h1>
        <p className="text-sm text-neutral-500 dark:text-[#A0A3AB] mt-1">
          App theme, accessibility preferences, and language options.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <BentoCard title="Appearance & Theme" subtitle="Toggle light or dark theme">
          <div className="space-y-4">
            <div className="flex items-center justify-between py-2 border-b border-neutral-100 dark:border-[#38393E]">
              <span className="text-xs font-medium">Theme Mode</span>
              <button
                onClick={toggleTheme}
                className="px-3.5 py-1.5 rounded-full text-xs font-medium border border-neutral-300 dark:border-[#4B4D54] capitalize"
              >
                {theme}
              </button>
            </div>

            <div className="flex items-center justify-between py-2 border-b border-neutral-100 dark:border-[#38393E]">
              <span className="text-xs font-medium">Large Text Mode</span>
              <button
                onClick={toggleLargeText}
                className={`px-3.5 py-1.5 rounded-full text-xs font-medium border ${
                  largeText
                    ? 'bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] border-transparent'
                    : 'border-neutral-300 dark:border-[#4B4D54]'
                }`}
              >
                {largeText ? 'Enabled' : 'Disabled'}
              </button>
            </div>
          </div>
        </BentoCard>

        <BentoCard title="Language & Session" subtitle="Language and caregiver desk">
          <div className="space-y-4">
            <div className="flex items-center justify-between py-2 border-b border-neutral-100 dark:border-[#38393E]">
              <span className="text-xs font-medium">Language</span>
              <button
                onClick={() => i18n.changeLanguage(i18n.language === 'en' ? 'hi' : 'en')}
                className="px-3.5 py-1.5 rounded-full text-xs font-mono border border-neutral-300 dark:border-[#4B4D54]"
              >
                {i18n.language === 'en' ? 'English (EN)' : 'Hindi (HI)'}
              </button>
            </div>

            <div className="text-xs text-neutral-500 dark:text-[#A0A3AB] pt-2">
              Logged in as <strong>{caregiver.name}</strong> ({caregiver.role}) • {caregiver.city} Hub
            </div>
          </div>
        </BentoCard>
      </div>
    </div>
  );
};

export default SettingsPage;
