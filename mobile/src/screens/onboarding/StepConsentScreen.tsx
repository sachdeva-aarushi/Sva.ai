import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useTranslation } from 'react-i18next';
import { OnboardingStackParamList } from '../../navigation/types';
import { useTheme } from '../../theme';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { useOnboardingStore } from '../../stores/onboardingStore';

type Props = NativeStackScreenProps<OnboardingStackParamList, 'StepConsent'>;

export const StepConsentScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const { t } = useTranslation();
  const finishOnboarding = useOnboardingStore((s) => s.finishOnboarding);
  const [loading, setLoading] = useState(false);

  const handleAgree = async () => {
    setLoading(true);
    await finishOnboarding();
    setLoading(false);
    navigation.getParent<any>()?.navigate('Main');
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      <ProgressBar currentStep={5} totalSteps={5} />

      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.header}>
          <Text
            style={[
              styles.title,
              {
                color: colors.text,
                fontSize: 28 * fontScale,
                fontFamily: typography.fonts.serifItalic,
              },
            ]}
          >
            {t('onboarding.consentTitle', 'Consent and privacy')}
          </Text>
          <Text style={[styles.subtitle, { color: colors.muted, fontSize: 14 * fontScale }]}>
            Step 5 of 5
          </Text>
        </View>

        <Card style={styles.consentCard}>
          <Text
            style={[
              styles.sectionTitle,
              {
                color: colors.text,
                fontSize: 16 * fontScale,
                fontFamily: typography.fonts.sansMedium,
              },
            ]}
          >
            What is saved
          </Text>
          <Text style={[styles.sectionBody, { color: colors.muted, fontSize: 14 * fontScale }]}>
            Your name, age, city, emergency contacts, conditions and medications.
          </Text>

          <Text
            style={[
              styles.sectionTitle,
              {
                color: colors.text,
                fontSize: 16 * fontScale,
                fontFamily: typography.fonts.sansMedium,
                marginTop: 16,
              },
            ]}
          >
            Who can see it
          </Text>
          <Text style={[styles.sectionBody, { color: colors.muted, fontSize: 14 * fontScale }]}>
            Only you, emergency responders when you trigger an emergency, and assigned caregivers for scheduled home visits.
          </Text>

          <Text
            style={[
              styles.sectionTitle,
              {
                color: colors.text,
                fontSize: 16 * fontScale,
                fontFamily: typography.fonts.sansMedium,
                marginTop: 16,
              },
            ]}
          >
            Your control
          </Text>
          <Text style={[styles.sectionBody, { color: colors.muted, fontSize: 14 * fontScale }]}>
            You can view, edit, download or delete your entire data anytime from Settings.
          </Text>
        </Card>
      </ScrollView>

      {/* Pinned Bottom Bar: Back and I agree with reduced width side by side */}
      <View style={[styles.bottomBar, { borderTopColor: colors.border, backgroundColor: colors.canvas }]}>
        <Button
          label={t('onboarding.back', 'Back')}
          variant="outline"
          onPress={() => navigation.goBack()}
          style={styles.navButton}
        />
        <Button
          label={t('onboarding.agreeBtn', 'I agree')}
          variant="primary"
          loading={loading}
          onPress={handleAgree}
          style={styles.navButton}
        />
      </View>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingTop: 20,
    paddingBottom: 24,
    flexGrow: 1,
  },
  header: {
    marginBottom: 20,
  },
  title: {
    marginBottom: 4,
  },
  subtitle: {
    marginTop: 2,
  },
  consentCard: {
    padding: 20,
    marginBottom: 20,
  },
  sectionTitle: {
    marginBottom: 6,
  },
  sectionBody: {
    lineHeight: 20,
  },
  bottomBar: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderTopWidth: 1,
    gap: 12,
  },
  navButton: {
    flex: 1,
  },
});
