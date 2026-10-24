import React, { createContext, useContext, useEffect, useState } from 'react';
import { useColorScheme } from 'react-native';
import Animated, { useSharedValue, useAnimatedStyle, withTiming } from 'react-native-reanimated';
import { lightPalette, darkPalette, ColorTokens, typography, shapes } from './tokens';
import { useSettingsStore } from '../stores/settingsStore';

interface ThemeContextType {
  colors: ColorTokens;
  isDark: boolean;
  typography: typeof typography;
  shapes: typeof shapes;
  fontScale: number;
}

const ThemeContext = createContext<ThemeContextType>({
  colors: lightPalette,
  isDark: false,
  typography,
  shapes,
  fontScale: 1.0,
});

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const systemScheme = useColorScheme();
  const themeMode = useSettingsStore((s) => s.theme);
  const largeText = useSettingsStore((s) => s.largeText);

  const isDark = themeMode === 'system' ? systemScheme === 'dark' : themeMode === 'dark';
  const colors = isDark ? darkPalette : lightPalette;
  const fontScale = largeText ? 1.25 : 1.0;

  const opacity = useSharedValue(1);

  useEffect(() => {
    opacity.value = 0.85;
    opacity.value = withTiming(1, { duration: 250 });
  }, [isDark]);

  const animatedStyle = useAnimatedStyle(() => ({
    flex: 1,
    opacity: opacity.value,
  }));

  return (
    <ThemeContext.Provider value={{ colors, isDark, typography, shapes, fontScale }}>
      <Animated.View style={[{ flex: 1, backgroundColor: colors.canvas }, animatedStyle]}>
        {children}
      </Animated.View>
    </ThemeContext.Provider>
  );
};

export const useTheme = () => useContext(ThemeContext);
