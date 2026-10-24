import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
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
import { useSettingsStore } from '../../stores/settingsStore';

type Props = NativeStackScreenProps<OnboardingStackParamList, 'StepDetails'>;

const GENDERS = [
  { key: 'female', label: 'Female' },
  { key: 'male', label: 'Male' },
  { key: 'other', label: 'Other' },
  { key: 'prefer_not_to_say', label: 'Prefer not to say' },
];

export const StepDetailsScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const { t } = useTranslation();
  const { details, setDetails } = useOnboardingStore();
  const setLanguage = useSettingsStore((s) => s.setLanguage);

  const [fullName, setFullName] = useState(details.fullName);
  const [age, setAge] = useState(details.age);
  const [gender, setGender] = useState(details.gender || 'female');
  const [city, setCity] = useState(details.city || 'Bengaluru');
  const [preferredLang, setPreferredLang] = useState<'en' | 'hi'>(details.preferredLanguage || 'en');
  const [errors, setErrors] = useState<{ fullName?: string; age?: string }>({});

  const validate = () => {
    const errs: typeof errors = {};
    if (!fullName.trim()) {
      errs.fullName = 'Please enter your name.';
    }
    const ageNum = parseInt(age, 10);
    if (!age || isNaN(ageNum) || ageNum < 1 || ageNum > 120) {
      errs.age = 'Please enter a valid age.';
    }
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleNext = () => {
    if (!validate()) return;
    setDetails({
      fullName: fullName.trim(),
      age: age.trim(),
      gender,
      city: city.trim(),
      preferredLanguage: preferredLang,
    });
    setLanguage(preferredLang);
    navigation.navigate('StepContacts');
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      <ProgressBar currentStep={1} totalSteps={5} />

      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={{ flex: 1 }}
      >
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          keyboardShouldPersistTaps="handled"
        >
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
              {t('onboarding.detailsTitle', 'Your details')}
            </Text>
            <Text style={[styles.subtitle, { color: colors.muted, fontSize: 14 * fontScale }]}>
              Step 1 of 5
            </Text>
          </View>

          <Input
            label={t('onboarding.name', 'Full name')}
            value={fullName}
            onChangeText={(txt) => {
              setFullName(txt);
              if (errors.fullName) setErrors((e) => ({ ...e, fullName: undefined }));
            }}
            placeholder="e.g. Ramesh Sharma"
            error={errors.fullName}
          />

          <Input
            label={t('onboarding.age', 'Age')}
            value={age}
            onChangeText={(txt) => {
              setAge(txt);
              if (errors.age) setErrors((e) => ({ ...e, age: undefined }));
            }}
            placeholder="e.g. 68"
            keyboardType="number-pad"
            maxLength={3}
            error={errors.age}
          />

          <Text
            style={[
              styles.fieldLabel,
              {
                color: colors.text,
                fontSize: 14 * fontScale,
                fontFamily: typography.fonts.sansMedium,
              },
            ]}
          >
            {t('onboarding.gender', 'Gender')}
          </Text>
          <View style={styles.chipRow}>
            {GENDERS.map((g) => (
              <Chip
                key={g.key}
                label={g.label}
                selected={gender === g.key}
                onPress={() => setGender(g.key)}
              />
            ))}
          </View>

          <Input
            label={t('onboarding.city', 'City')}
            value={city}
            onChangeText={setCity}
            placeholder="e.g. Bengaluru, Mumbai, Delhi"
          />

          <Text
            style={[
              styles.fieldLabel,
              {
                color: colors.text,
                fontSize: 14 * fontScale,
                fontFamily: typography.fonts.sansMedium,
              },
            ]}
          >
            {t('onboarding.preferredLang', 'Language')}
          </Text>
          <View style={styles.chipRow}>
            <Chip
              label="English"
              selected={preferredLang === 'en'}
              onPress={() => setPreferredLang('en')}
            />
            <Chip
              label="हिन्दी"
              selected={preferredLang === 'hi'}
              onPress={() => setPreferredLang('hi')}
            />
          </View>
        </ScrollView>

        {/* Pinned Bottom Bar */}
        <View style={[styles.bottomBar, { borderTopColor: colors.border, backgroundColor: colors.canvas }]}>
          <Button
            label={t('onboarding.next', 'Next')}
            variant="primary"
            onPress={handleNext}
          />
        </View>
      </KeyboardAvoidingView>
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
  fieldLabel: {
    marginBottom: 10,
    marginTop: 6,
  },
  chipRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 16,
  },
  bottomBar: {
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderTopWidth: 1,
  },
});
