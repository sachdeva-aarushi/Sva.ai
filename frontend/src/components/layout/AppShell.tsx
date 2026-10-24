import React from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useUiStore } from '@/stores/uiStore';
import { useSessionStore } from '@/stores/sessionStore';
import { useEmergencyStore } from '@/stores/emergencyStore';
import { realtime } from '@/lib/realtime/websocketMock';
import { ThemeToggle } from './ThemeToggle';
import { OfflineBanner } from './OfflineBanner';
import { CommandPalette } from './CommandPalette';
import {
  LayoutDashboard,
  Inbox,
  CalendarCheck,
  Clock,
  ShieldAlert,
  User,
  Settings,
  PlusCircle,
  Search,
  Type,
  AlertOctagon,
  Menu,
  Star,
  CheckCircle2,
} from 'lucide-react';
import { cn } from '@/lib/utils';

export const AppShell: React.FC = () => {
  const { t, i18n } = useTranslation();
  const location = useLocation();
  const {
    largeText,
    toggleLargeText,
    sidebarCollapsed,
    toggleSidebar,
    setCommandPaletteOpen,
  } = useUiStore();
  const { caregiver, toggleAvailability } = useSessionStore();
  const { openUrgentAlert } = useEmergencyStore();

  const navItems = [
    { label: 'Overview', to: '/dashboard', icon: LayoutDashboard, exact: true },
    { label: 'My cases', to: '/cases', icon: Inbox, badge: '2' },
    { label: 'My visits', to: '/visits', icon: CalendarCheck, badge: '4' },
    { label: 'Availability', to: '/availability', icon: Clock },
    { label: 'Area alerts', to: '/alerts', icon: ShieldAlert, badge: '1' },
    { label: 'My profile', to: '/profile', icon: User },
    { label: 'Settings', to: '/settings', icon: Settings },
  ];

  const handleSimulateRequest = () => {
    realtime.simulateNewRequest();
  };

  const toggleLang = () => {
    const next = i18n.language === 'en' ? 'hi' : 'en';
    i18n.changeLanguage(next);
  };

  return (
    <div className="min-h-screen bg-[var(--canvas)] text-[var(--text-primary)] flex flex-col font-sans selection:bg-neutral-900 selection:text-white dark:selection:bg-white dark:selection:text-black">
      <OfflineBanner />
      <CommandPalette />

      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar */}
        <aside
          className={cn(
            'bg-white dark:bg-[#2B2C30] border-r border-[#E5E7EB] dark:border-[#38393E] transition-all duration-300 flex flex-col justify-between shrink-0 z-30',
            sidebarCollapsed ? 'w-[76px]' : 'w-[250px]'
          )}
        >
          <div>
            {/* Header Brand */}
            <div className="h-16 px-5 flex items-center justify-between border-b border-neutral-100 dark:border-[#38393E]">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-full bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] flex items-center justify-center font-serif italic font-bold text-[18px]">
                  s
                </div>
                {!sidebarCollapsed && (
                  <div className="flex items-baseline gap-1.5">
                    <span className="font-serif italic text-[20px] font-bold tracking-tight text-[#111315] dark:text-[#ECECEC]">
                      sva.ai
                    </span>
                    <span className="text-[10px] font-mono uppercase text-[#6B7280] dark:text-[#A0A3AB] tracking-wider">
                      Caregiver
                    </span>
                  </div>
                )}
              </div>
              <button
                onClick={toggleSidebar}
                aria-label="Toggle navigation drawer"
                className="p-1.5 rounded-full hover:bg-neutral-100 dark:hover:bg-[#38393E] text-neutral-500 transition-colors"
              >
                <Menu className="w-4 h-4 stroke-[1.5]" />
              </button>
            </div>

            {/* Nav Links */}
            <nav className="p-3 space-y-1">
              {navItems.map((item) => {
                const isActive = item.exact
                  ? location.pathname === item.to
                  : location.pathname.startsWith(item.to);

                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={cn(
                      'flex items-center gap-3 px-3 py-2.5 rounded-2xl text-[13px] font-medium transition-all group',
                      isActive
                        ? 'bg-[#111315] dark:bg-[#ECECEC] text-white dark:text-[#111315] shadow-sm'
                        : 'text-neutral-600 dark:text-[#A0A3AB] hover:text-neutral-900 dark:hover:text-[#ECECEC] hover:bg-neutral-100/70 dark:hover:bg-[#38393E]/60'
                    )}
                  >
                    <item.icon
                      className={cn(
                        'w-4 h-4 shrink-0 stroke-[1.75]',
                        isActive ? 'text-white dark:text-[#111315]' : 'text-neutral-500 group-hover:text-neutral-900 dark:group-hover:text-[#ECECEC]'
                      )}
                    />
                    {!sidebarCollapsed && (
                      <span className="truncate flex-1">{item.label}</span>
                    )}
                    {!sidebarCollapsed && item.badge && (
                      <span
                        className={cn(
                          'px-2 py-0.5 text-[10px] font-mono rounded-full font-semibold',
                          isActive
                            ? 'bg-white dark:bg-[#111315] text-black dark:text-white'
                            : 'bg-neutral-200 dark:bg-[#38393E] text-neutral-800 dark:text-[#ECECEC]'
                        )}
                      >
                        {item.badge}
                      </span>
                    )}
                  </NavLink>
                );
              })}
            </nav>
          </div>

          {/* Bottom Caregiver Profile Card & Emergency Safety Trigger */}
          <div className="p-3 border-t border-neutral-100 dark:border-[#38393E] space-y-2">
            <button
              onClick={() => openUrgentAlert()}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-2xl border border-red-300 dark:border-red-900/60 bg-red-50 dark:bg-red-950/40 hover:bg-red-100 dark:hover:bg-red-900/40 text-[12px] font-medium text-red-700 dark:text-red-400 transition-colors"
            >
              <AlertOctagon className="w-4 h-4 text-red-600 dark:text-red-400 shrink-0" />
              {!sidebarCollapsed && <span>Raise emergency</span>}
            </button>

            {!sidebarCollapsed && (
              <div className="pt-2 px-1">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 truncate">
                    <span className="text-[13px] font-semibold text-neutral-900 dark:text-[#ECECEC] truncate">
                      {caregiver.name}
                    </span>
                    <CheckCircle2 className="w-3.5 h-3.5 text-neutral-700 dark:text-[#ECECEC] shrink-0" />
                  </div>
                  <span className="flex items-center gap-0.5 text-[11px] font-mono font-medium text-neutral-800 dark:text-[#ECECEC]">
                    <Star className="w-3 h-3 fill-current" />
                    4.95
                  </span>
                </div>
                <div className="text-[11px] text-neutral-500 dark:text-[#A0A3AB] font-mono mt-0.5">
                  {caregiver.role} • {caregiver.city}
                </div>
              </div>
            )}
          </div>
        </aside>

        {/* Right Main Body */}
        <div className="flex-1 flex flex-col min-w-0 overflow-y-auto custom-scrollbar">
          {/* Topbar */}
          <header className="h-16 px-6 sm:px-8 bg-white/80 dark:bg-[#2B2C30]/80 backdrop-blur-none border-b border-[#E5E7EB] dark:border-[#38393E] flex items-center justify-between gap-4 sticky top-0 z-20">
            <button
              onClick={() => setCommandPaletteOpen(true)}
              className="flex items-center gap-2.5 px-3.5 py-1.5 rounded-full border border-neutral-300 dark:border-[#38393E] bg-neutral-50 dark:bg-[#242528] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-neutral-500 dark:text-[#A0A3AB] text-[13px] w-full max-w-sm transition-colors text-left"
            >
              <Search className="w-3.5 h-3.5 shrink-0 text-neutral-400" />
              <span className="truncate flex-1">Search cases or visits...</span>
              <kbd className="hidden sm:inline-block px-2 py-0.5 text-[10px] font-mono bg-white dark:bg-[#2B2C30] border border-neutral-300 dark:border-[#38393E] rounded-md text-neutral-500 dark:text-[#A0A3AB]">
                ⌘K
              </kbd>
            </button>

            <div className="flex items-center gap-2 sm:gap-3 shrink-0">
              {/* Availability Quick Toggle */}
              <button
                onClick={toggleAvailability}
                className={cn(
                  'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[12px] font-medium border transition-colors',
                  caregiver.isAvailableNow
                    ? 'border-neutral-900 dark:border-[#ECECEC] bg-neutral-900 dark:bg-[#ECECEC] text-white dark:text-[#111315]'
                    : 'border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] text-neutral-600 dark:text-[#A0A3AB]'
                )}
              >
                <span
                  className={cn(
                    'w-2 h-2 rounded-full',
                    caregiver.isAvailableNow ? 'bg-white dark:bg-[#111315] animate-pulse' : 'bg-neutral-400'
                  )}
                />
                <span className="hidden md:inline">
                  {caregiver.isAvailableNow ? 'Available now' : 'On break'}
                </span>
              </button>

              {/* Demo Mode Button */}
              <button
                onClick={handleSimulateRequest}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-[12px] font-medium text-neutral-800 dark:text-[#ECECEC] transition-colors"
              >
                <PlusCircle className="w-3.5 h-3.5" />
                <span className="hidden lg:inline">Simulate new request</span>
              </button>

              {/* Theme Toggle */}
              <ThemeToggle />

              {/* Large Text Accessibility Toggle */}
              <button
                onClick={toggleLargeText}
                title="Toggle large text mode"
                className={cn(
                  'p-2 rounded-full border transition-colors',
                  largeText
                    ? 'border-neutral-900 dark:border-[#ECECEC] bg-neutral-900 dark:bg-[#ECECEC] text-white dark:text-[#111315]'
                    : 'border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-neutral-700 dark:text-[#ECECEC]'
                )}
              >
                <Type className="w-4 h-4 stroke-[1.5]" />
              </button>

              {/* Language Switcher */}
              <button
                onClick={toggleLang}
                className="px-3 py-1 rounded-full border border-neutral-300 dark:border-[#38393E] bg-white dark:bg-[#2B2C30] hover:bg-neutral-100 dark:hover:bg-[#38393E] text-[12px] font-mono text-neutral-800 dark:text-[#ECECEC] transition-colors"
              >
                {i18n.language === 'en' ? 'HI' : 'EN'}
              </button>
            </div>
          </header>

          {/* Routed Page Outlet */}
          <main className="flex-1 p-6 sm:p-8 max-w-7xl w-full mx-auto">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
};
