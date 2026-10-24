import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  Linking,
  Pressable,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { Moon, Sun, Phone, MessageSquare, ArrowRight } from 'lucide-react-native';
import { useTranslation } from 'react-i18next';
import { RootStackParamList } from '../navigation/types';
import { useTheme } from '../theme';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { CONTACTS } from '../lib/constants/contact';
import { useSettingsStore } from '../stores/settingsStore';
import { useOnboardingStore } from '../stores/onboardingStore';
import { useAuthStore } from '../stores/authStore';

interface Props {
  navigation: NativeStackNavigationProp<RootStackParamList>;
}

export const LandingScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale, isDark } = useTheme();
  const { t } = useTranslation();
  const { setTheme } = useSettingsStore();
  const { isOnboarded, details } = useOnboardingStore();
  const { isAuthenticated } = useAuthStore();

  const handleCallTollFree = () => {
    Linking.openURL(`tel:${CONTACTS.TOLL_FREE_RAW}`);
  };

  const handleCallEmergency = () => {
    Linking.openURL(`tel:${CONTACTS.AMBULANCE_108}`);
  };

  const toggleTheme = () => {
    setTheme(isDark ? 'light' : 'dark');
  };

  const handlePrimaryAction = () => {
    if (isOnboarded) {
      // 2nd time returning user goes straight to chat and call page
      navigation.navigate('Main');
    } else {
      // 1st time user goes to auth/signup then onboarding
      navigation.navigate('Auth', { screen: 'SignUp' });
    }
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      {/* Soft blurred grey shape behind hero */}
      <View
        pointerEvents="none"
        style={[
          styles.softHeroShape,
          {
            backgroundColor: isDark ? 'rgba(58, 58, 62, 0.45)' : 'rgba(227, 227, 223, 0.65)',
          },
        ]}
      />

      {/* Top Header bar with logo and theme toggle */}
      <View style={[styles.header, { borderBottomColor: colors.border }]}>
        <Text style={[styles.logoText, { color: colors.text }]}>sva.ai</Text>
        <Pressable
          onPress={toggleTheme}
          accessibilityRole="button"
          accessibilityLabel="Toggle theme"
          style={[styles.themeToggleBtn, { backgroundColor: colors.fillSoft }]}
        >
          {isDark ? (
            <Sun size={18} color={colors.text} />
          ) : (
            <Moon size={18} color={colors.text} />
          )}
        </Pressable>
      </View>

      <View style={styles.mainContent}>
        {/* Hero Section */}
        <View style={styles.heroSection}>
          <Text
            style={[
              styles.headlineInter,
              {
                color: colors.text,
                fontSize: 34 * fontScale,
                fontFamily: typography.fonts.sansSemiBold,
                letterSpacing: typography.letterSpacing.tight,
              },
            ]}
          >
            {isOnboarded ? 'Welcome back,' : t('landing.headline', 'Care at home,')}
          </Text>
          <Text
            style={[
              styles.headlinePlayfair,
              {
                color: colors.text,
                fontSize: 34 * fontScale,
                fontFamily: typography.fonts.serifItalic,
                letterSpacing: typography.letterSpacing.tight,
              },
            ]}
          >
            {isOnboarded
              ? `${details.fullName || 'to your care'}.`
              : t('landing.headlineItalic', 'in your own language.')}
          </Text>
        </View>

        {/* Action Card */}
        <Card style={styles.tollFreeCard}>
          <Text
            style={[
              styles.tollFreeLabel,
              {
                color: colors.muted,
                fontSize: 14 * fontScale,
                fontFamily: typography.fonts.sansMedium,
              },
            ]}
          >
            {isOnboarded ? 'Ready for assistance' : t('landing.tollFree', 'Toll free')}
          </Text>
          <Text
            style={[
              styles.tollFreeNumber,
              {
                color: colors.text,
                fontSize: isOnboarded ? 22 * fontScale : 28 * fontScale,
                fontFamily: typography.fonts.serifItalic,
              },
            ]}
          >
            {isOnboarded ? 'Talk or type with AI agent' : CONTACTS.TOLL_FREE}
          </Text>

          <View style={styles.buttonStack}>
            <Button
              label={isOnboarded ? 'Open chat & call' : t('landing.getStarted', 'Get started')}
              variant="primary"
              onPress={handlePrimaryAction}
              style={{ marginBottom: 12 }}
            />
            <Button
              label={t('landing.callNow', 'Call now')}
              variant="secondary"
              onPress={handleCallTollFree}
            />
          </View>
        </Card>

        {/* Auxiliary Links */}
        {isOnboarded ? (
          <Button
            label="View emergency contacts & profile"
            variant="text"
            onPress={() => navigation.navigate('Profile')}
            style={{ marginTop: 8 }}
          />
        ) : (
          <Button
            label={t('landing.haveAccount', 'I have an account')}
            variant="text"
            onPress={() => navigation.navigate('Auth', { screen: 'SignIn' })}
            style={{ marginTop: 8 }}
          />
        )}
      </View>

      {/* Bottom strip: emergency note */}
      <Pressable
        onPress={handleCallEmergency}
        style={[
          styles.bottomStrip,
          {
            borderTopColor: colors.border,
            backgroundColor: colors.surfaceSoft,
          },
        ]}
      >
        <Phone size={14} color={colors.callRed} style={{ marginRight: 6 }} />
        <Text
          style={[
            styles.bottomStripText,
            {
              color: colors.text,
              fontSize: 13 * fontScale,
              fontFamily: typography.fonts.sansMedium,
            },
          ]}
        >
          {t('landing.emergencyBottom', 'In an emergency, call 108 first.')}
        </Text>
      </Pressable>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  softHeroShape: {
    position: 'absolute',
    top: 60,
    alignSelf: 'center',
    width: 320,
    height: 240,
    borderRadius: 120,
    opacity: 0.6,
  },
  header: {
    height: 56,
    paddingHorizontal: 20,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderBottomWidth: 1,
  },
  logoText: {
    fontSize: 20,
    fontWeight: '600',
    letterSpacing: -0.5,
  },
  themeToggleBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  mainContent: {
    flex: 1,
    paddingHorizontal: 20,
    justifyContent: 'center',
  },
  heroSection: {
    marginBottom: 28,
  },
  headlineInter: {
    lineHeight: 40,
  },
  headlinePlayfair: {
    lineHeight: 42,
    marginTop: 2,
  },
  tollFreeCard: {
    paddingVertical: 24,
    marginBottom: 8,
  },
  tollFreeLabel: {
    marginBottom: 4,
  },
  tollFreeNumber: {
    marginBottom: 20,
  },
  buttonStack: {
    width: '100%',
  },
  bottomStrip: {
    paddingVertical: 14,
    paddingHorizontal: 16,
    borderTopWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
  },
  bottomStripText: {
    textAlign: 'center',
  },
});
