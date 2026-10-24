import React from 'react';
import { useThemeStore } from '@/stores/themeStore';
import { motion, AnimatePresence } from 'framer-motion';
import { Sun, Moon } from 'lucide-react';
import { framerPresets } from '@/lib/motion/presets';

export const ThemeToggle: React.FC = () => {
  const { theme, toggleTheme } = useThemeStore();
  const isDark = theme === 'dark';

  return (
    <button
      onClick={toggleTheme}
      aria-label={`Switch to ${isDark ? 'light' : 'dark'} theme`}
      className="relative p-2 rounded-full border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] text-neutral-800 dark:text-[#ECECEC] hover:bg-neutral-100 dark:hover:bg-[#38393E] transition-colors overflow-hidden"
    >
      <AnimatePresence mode="wait" initial={false}>
        {isDark ? (
          <motion.div
            key="moon"
            variants={framerPresets.themeIcon}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <Moon className="w-4 h-4 stroke-[1.75]" />
          </motion.div>
        ) : (
          <motion.div
            key="sun"
            variants={framerPresets.themeIcon}
            initial="initial"
            animate="animate"
            exit="exit"
          >
            <Sun className="w-4 h-4 stroke-[1.75]" />
          </motion.div>
        )}
      </AnimatePresence>
    </button>
  );
};
