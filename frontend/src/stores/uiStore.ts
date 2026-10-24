import { create } from 'zustand';

interface UiStoreState {
  largeText: boolean;
  toggleLargeText: () => void;
  sidebarCollapsed: boolean;
  setSidebarCollapsed: (collapsed: boolean) => void;
  toggleSidebar: () => void;
  commandPaletteOpen: boolean;
  setCommandPaletteOpen: (open: boolean) => void;
  liveNotification: string | null;
  setLiveNotification: (msg: string | null) => void;
}

export const useUiStore = create<UiStoreState>((set) => ({
  largeText: false,
  toggleLargeText: () =>
    set((state) => {
      const next = !state.largeText;
      if (typeof document !== 'undefined') {
        if (next) {
          document.documentElement.classList.add('large-text');
        } else {
          document.documentElement.classList.remove('large-text');
        }
      }
      return { largeText: next };
    }),
  sidebarCollapsed: false,
  setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),
  toggleSidebar: () => set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),
  commandPaletteOpen: false,
  setCommandPaletteOpen: (open) => set({ commandPaletteOpen: open }),
  liveNotification: null,
  setLiveNotification: (msg) => set({ liveNotification: msg }),
}));
