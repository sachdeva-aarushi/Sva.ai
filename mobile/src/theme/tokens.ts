export interface ColorTokens {
  canvas: string;
  surface: string;
  surfaceSoft: string;
  border: string;
  text: string;
  muted: string;
  fillSoft: string;
  ink: string;
  inkContrast: string;
  callRed: string;
  callRedBg: string;
  callRedBorder: string;
  overlay: string;
}

export const lightPalette: ColorTokens = {
  canvas: '#F2F2F0',
  surface: '#FFFFFF',
  surfaceSoft: '#F8F8F6',
  border: '#E3E3DF',
  text: '#141414',
  muted: '#6B6B67',
  fillSoft: '#ECECE9',
  ink: '#141414',
  inkContrast: '#FFFFFF',
  callRed: '#D92D20',
  callRedBg: '#FEF3F2',
  callRedBorder: '#FECDCA',
  overlay: 'rgba(20, 20, 20, 0.4)',
};

export const darkPalette: ColorTokens = {
  canvas: '#1F1F21',
  surface: '#29292C',
  surfaceSoft: '#232326',
  border: '#3A3A3E',
  text: '#EDEDED',
  muted: '#9A9A9F',
  fillSoft: '#333337',
  ink: '#EDEDED',
  inkContrast: '#141414',
  callRed: '#EF4B3F',
  callRedBg: '#3B1817',
  callRedBorder: '#5C2220',
  overlay: 'rgba(0, 0, 0, 0.65)',
};

export const typography = {
  fonts: {
    sans: 'Inter_400Regular',
    sansMedium: 'Inter_500Medium',
    sansSemiBold: 'Inter_600SemiBold',
    serifItalic: 'PlayfairDisplay_600SemiBold_Italic',
  },
  sizes: {
    xs: 12,
    sm: 14,
    body: 16,
    lg: 18,
    xl: 22,
    xxl: 28,
    display: 34,
  },
  letterSpacing: {
    tight: -0.6, // ~-0.03em on display
    normal: 0,
    wide: 0.3,
  },
} as const;

export const shapes = {
  radii: {
    input: 16,
    card: 24,
    sheet: 28,
    full: 9999,
  },
  borderWidth: 1,
  spacing: {
    1: 4,
    2: 8,
    3: 12,
    4: 16,
    5: 20,
    6: 24,
    8: 32,
    10: 40,
    12: 48,
  },
} as const;
