import React from 'react';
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
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { Chip } from '../../components/ui/Chip';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { useOnboardingStore } from '../../stores/onboardingStore';
import { COMMON_CONDITIONS } from '../../lib/mocks/data';

type Props = NativeStackScreenProps<OnboardingStackParamList, 'StepConditions'>;

export const StepConditionsScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const { t } = useTranslation();
  const {
    healthIssues,
    toggleHealthIssue,
    otherHealthIssue,
    setOtherHealthIssue,
  } = useOnboardingStore();

  const handleNext = () => {
    navigation.navigate('StepMedications');
  };

  const handleSkip = () => {
    navigation.navigate('StepMedications');
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      <ProgressBar currentStep={3} totalSteps={5} />

      <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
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
            {t('onboarding.healthTitle', 'Health issues')}
          </Text>
          <Text style={[styles.subtitle, { color: colors.muted, fontSize: 14 * fontScale }]}>
            {t('onboarding.healthHelper', 'Choose any that apply, or skip.')}
          </Text>
        </View>

        <View style={styles.chipGrid}>
          {COMMON_CONDITIONS.map((cond) => (
            <Chip
              key={cond}
              label={cond}
              selected={healthIssues.includes(cond)}
              onPress={() => toggleHealthIssue(cond)}
            />
          ))}
        </View>

        <Input
          label="Other health condition"
          value={otherHealthIssue}
          onChangeText={setOtherHealthIssue}
          placeholder="e.g. Hypertension, Migraine"
          helperText="Type any other ongoing health condition"
          containerStyle={{ marginTop: 8 }}
        />
      </ScrollView>

      {/* Pinned Bottom Bar: Back, Skip, Next with reduced widths */}
      <View style={[styles.bottomBar, { borderTopColor: colors.border, backgroundColor: colors.canvas }]}>
        <Button
          label={t('onboarding.back', 'Back')}
          variant="outline"
          onPress={() => navigation.goBack()}
          style={styles.navButton}
        />
        <Button
          label={t('onboarding.skip', 'Skip')}
          variant="text"
          onPress={handleSkip}
          style={styles.skipButton}
        />
        <Button
          label={t('onboarding.next', 'Next')}
          variant="primary"
          onPress={handleNext}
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
  },
  header: {
    marginBottom: 24,
  },
  title: {
    marginBottom: 4,
  },
  subtitle: {
    marginTop: 2,
  },
  chipGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 16,
  },
  bottomBar: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderTopWidth: 1,
    gap: 10,
  },
  navButton: {
    flex: 1,
  },
  skipButton: {
    paddingHorizontal: 12,
  },
});
