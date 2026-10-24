import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useTheme } from '../theme';
import { Button } from '../components/ui/Button';
import { useAuthStore } from '../stores/authStore';
import { useOnboardingStore } from '../stores/onboardingStore';

export const MainPlaceholderScreen: React.FC = () => {
  const { colors, typography } = useTheme();
  const signOut = useAuthStore((s) => s.signOut);
  const resetOnboarding = useOnboardingStore((s) => s.resetOnboarding);

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      <View style={styles.content}>
        <Text
          style={[
            styles.title,
            {
              color: colors.text,
              fontFamily: typography.fonts.serifItalic,
            },
          ]}
        >
          sva.ai
        </Text>
        <Text style={[styles.subtitle, { color: colors.muted }]}>
          Care at home. Onboarding complete.
        </Text>

        <View style={styles.actions}>
          <Button
            label="Reset Onboarding (Dev)"
            variant="outline"
            onPress={resetOnboarding}
            style={{ marginBottom: 12 }}
          />
          <Button
            label="Sign out"
            variant="destructive"
            onPress={signOut}
          />
        </View>
      </View>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  content: {
    flex: 1,
    paddingHorizontal: 24,
    justifyContent: 'center',
    alignItems: 'center',
  },
  title: {
    fontSize: 32,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 16,
    marginBottom: 32,
  },
  actions: {
    width: '100%',
  },
});
