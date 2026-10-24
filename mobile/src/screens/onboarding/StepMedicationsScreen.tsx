import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Pressable,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { Trash2 } from 'lucide-react-native';
import { useTranslation } from 'react-i18next';
import { OnboardingStackParamList } from '../../navigation/types';
import { useTheme } from '../../theme';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { useOnboardingStore } from '../../stores/onboardingStore';

type Props = NativeStackScreenProps<OnboardingStackParamList, 'StepMedications'>;

export const StepMedicationsScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const { t } = useTranslation();
  const {
    medications,
    addMedication,
    deleteMedication,
  } = useOnboardingStore();

  const [name, setName] = useState('');
  const [dose, setDose] = useState('');
  const [frequency, setFrequency] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const handleAdd = () => {
    if (!name.trim()) {
      setFormError('Please enter medicine name.');
      return;
    }
    addMedication({
      name: name.trim(),
      dose: dose.trim() || '1 tablet',
      frequency: frequency.trim() || 'Daily',
    });
    setName('');
    setDose('');
    setFrequency('');
    setFormError(null);
  };

  const handleNext = () => {
    navigation.navigate('StepConsent');
  };

  const handleSkip = () => {
    navigation.navigate('StepConsent');
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      <ProgressBar currentStep={4} totalSteps={5} />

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
            {t('onboarding.medsTitle', 'Medicines')}
          </Text>
          <Text style={[styles.subtitle, { color: colors.muted, fontSize: 14 * fontScale }]}>
            {t('onboarding.medsHelper', 'Add everyday medicines, or skip.')}
          </Text>
        </View>

        {medications.map((med) => (
          <Card key={med.id} style={styles.medCard}>
            <View style={styles.medRow}>
              <View style={{ flex: 1 }}>
                <Text
                  style={[
                    styles.medName,
                    {
                      color: colors.text,
                      fontSize: 16 * fontScale,
                      fontFamily: typography.fonts.sansMedium,
                    },
                  ]}
                >
                  {med.name}
                </Text>
                <Text style={[styles.medDetails, { color: colors.muted }]}>
                  {med.dose} • {med.frequency}
                </Text>
              </View>
              <Pressable
                onPress={() => deleteMedication(med.id)}
                style={styles.deleteBtn}
              >
                <Trash2 size={18} color={colors.callRed} />
              </Pressable>
            </View>
          </Card>
        ))}

        <View style={styles.addForm}>
          <Text
            style={[
              styles.formTitle,
              {
                color: colors.text,
                fontSize: 16 * fontScale,
                fontFamily: typography.fonts.sansMedium,
              },
            ]}
          >
            Add a medicine
          </Text>

          {formError ? (
            <Text style={[styles.formError, { color: colors.callRed }]}>{formError}</Text>
          ) : null}

          <Input
            label="Medicine name"
            value={name}
            onChangeText={setName}
            placeholder="e.g. Metformin 500mg"
          />
          <Input
            label="Dose"
            value={dose}
            onChangeText={setDose}
            placeholder="e.g. 1 tablet, 5ml"
          />
          <Input
            label="How often"
            value={frequency}
            onChangeText={setFrequency}
            placeholder="e.g. Twice daily after food, Morning"
          />

          <Button
            label="Add medicine"
            variant="secondary"
            onPress={handleAdd}
            style={{ marginTop: 4, marginBottom: 8 }}
          />
        </View>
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
    marginBottom: 20,
  },
  title: {
    marginBottom: 4,
  },
  subtitle: {
    marginTop: 2,
  },
  medCard: {
    marginBottom: 10,
    padding: 16,
  },
  medRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  medName: {
    marginBottom: 4,
  },
  medDetails: {
    fontSize: 13,
  },
  deleteBtn: {
    padding: 6,
  },
  addForm: {
    marginTop: 12,
  },
  formTitle: {
    marginBottom: 12,
  },
  formError: {
    fontSize: 13,
    marginBottom: 8,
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
