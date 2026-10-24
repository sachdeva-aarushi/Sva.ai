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
import { Check, Trash2 } from 'lucide-react-native';
import { useTranslation } from 'react-i18next';
import { OnboardingStackParamList } from '../../navigation/types';
import { useTheme } from '../../theme';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { useOnboardingStore } from '../../stores/onboardingStore';
import { SEEDED_CONTACTS } from '../../lib/mocks/data';

type Props = NativeStackScreenProps<OnboardingStackParamList, 'StepContacts'>;

export const StepContactsScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const { t } = useTranslation();
  const {
    contacts,
    addContact,
    deleteContact,
    setPrimaryContact,
    hasConfirmedContactPermission,
    setHasConfirmedContactPermission,
    setContacts,
  } = useOnboardingStore();

  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [relation, setRelation] = useState('Child');
  const [formError, setFormError] = useState<string | null>(null);
  const [permissionError, setPermissionError] = useState(false);

  React.useEffect(() => {
    if (contacts.length === 0) {
      setContacts([SEEDED_CONTACTS[0]]);
    }
  }, []);

  const validatePhone = (num: string) => {
    const cleaned = num.replace(/\s+/g, '');
    const indianRegex = /^(\+91)?[6-9]\d{9}$/;
    return indianRegex.test(cleaned);
  };

  const handleAdd = () => {
    if (!name.trim()) {
      setFormError('Please enter contact name.');
      return;
    }
    if (!validatePhone(phone.trim())) {
      setFormError('Enter a valid 10-digit Indian phone number.');
      return;
    }
    const formatted = phone.startsWith('+91') ? phone.trim() : '+91 ' + phone.trim();
    addContact({
      name: name.trim(),
      phone: formatted,
      relation,
      isPrimary: contacts.length === 0,
    });
    setName('');
    setPhone('');
    setFormError(null);
  };

  const handleNext = () => {
    if (contacts.length === 0) {
      setFormError('Add at least one emergency contact.');
      return;
    }
    if (!hasConfirmedContactPermission) {
      setPermissionError(true);
      return;
    }
    navigation.navigate('StepConditions');
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      <ProgressBar currentStep={2} totalSteps={5} />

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
            {t('onboarding.contactsTitle', 'Emergency contacts')}
          </Text>
          <Text style={[styles.subtitle, { color: colors.muted, fontSize: 14 * fontScale }]}>
            {t('onboarding.contactsHelper', 'Add 1 to 3 people to inform when needed.')}
          </Text>
        </View>

        {contacts.map((contact) => (
          <Card key={contact.id} style={styles.contactCard}>
            <View style={styles.contactRow}>
              <View style={{ flex: 1 }}>
                <View style={styles.nameRow}>
                  <Text
                    style={[
                      styles.contactName,
                      {
                        color: colors.text,
                        fontSize: 16 * fontScale,
                        fontFamily: typography.fonts.sansMedium,
                      },
                    ]}
                  >
                    {contact.name}
                  </Text>
                  {contact.isPrimary && (
                    <View style={[styles.primaryTag, { borderColor: colors.border }]}>
                      <Text style={[styles.primaryTagText, { color: colors.text }]}>Primary</Text>
                    </View>
                  )}
                </View>
                <Text style={[styles.contactDetails, { color: colors.muted }]}>
                  {contact.relation} • {contact.phone}
                </Text>
              </View>

              <View style={styles.contactActions}>
                {!contact.isPrimary && (
                  <Pressable
                    onPress={() => setPrimaryContact(contact.id)}
                    style={styles.makePrimaryBtn}
                  >
                    <Text style={[styles.makePrimaryText, { color: colors.muted }]}>
                      Make primary
                    </Text>
                  </Pressable>
                )}
                {contacts.length > 1 && (
                  <Pressable
                    onPress={() => deleteContact(contact.id)}
                    style={styles.deleteBtn}
                  >
                    <Trash2 size={18} color={colors.callRed} />
                  </Pressable>
                )}
              </View>
            </View>
          </Card>
        ))}

        {contacts.length < 3 && (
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
              Add another contact ({contacts.length}/3)
            </Text>

            {formError ? (
              <Text style={[styles.formError, { color: colors.callRed }]}>{formError}</Text>
            ) : null}

            <Input
              label="Contact name"
              value={name}
              onChangeText={setName}
              placeholder="e.g. Ananya Sharma"
            />
            <Input
              label="Phone number (+91)"
              value={phone}
              onChangeText={setPhone}
              placeholder="e.g. 9845012345"
              keyboardType="phone-pad"
            />
            <Input
              label="Relation"
              value={relation}
              onChangeText={setRelation}
              placeholder="e.g. Child, Spouse, Doctor"
            />

            <Button
              label="Add contact"
              variant="secondary"
              onPress={handleAdd}
              style={{ marginTop: 4, marginBottom: 16 }}
            />
          </View>
        )}

        <Pressable
          onPress={() => {
            setHasConfirmedContactPermission(!hasConfirmedContactPermission);
            setPermissionError(false);
          }}
          accessibilityRole="checkbox"
          accessibilityState={{ checked: hasConfirmedContactPermission }}
          style={styles.checkboxContainer}
        >
          <View
            style={[
              styles.checkboxBox,
              {
                borderColor: permissionError ? colors.callRed : hasConfirmedContactPermission ? colors.ink : colors.border,
                backgroundColor: hasConfirmedContactPermission ? colors.ink : 'transparent',
              },
            ]}
          >
            {hasConfirmedContactPermission && <Check size={14} color={colors.inkContrast} strokeWidth={3} />}
          </View>
          <Text
            style={[
              styles.checkboxLabel,
              {
                color: permissionError ? colors.callRed : colors.text,
                fontSize: 14 * fontScale,
                fontFamily: typography.fonts.sans,
              },
            ]}
          >
            {t('onboarding.knownCheckbox', 'This person knows I have added them.')}
          </Text>
        </Pressable>
      </ScrollView>

      {/* Pinned Bottom Bar with reduced width Back and Next buttons */}
      <View style={[styles.bottomBar, { borderTopColor: colors.border, backgroundColor: colors.canvas }]}>
        <Button
          label={t('onboarding.back', 'Back')}
          variant="outline"
          onPress={() => navigation.goBack()}
          style={styles.navButton}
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
  contactCard: {
    marginBottom: 12,
    padding: 16,
  },
  contactRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  nameRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  contactName: {
    marginRight: 8,
  },
  primaryTag: {
    borderWidth: 1,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 9999,
  },
  primaryTagText: {
    fontSize: 11,
  },
  contactDetails: {
    fontSize: 13,
    marginTop: 4,
  },
  contactActions: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  makePrimaryBtn: {
    marginRight: 12,
    paddingVertical: 4,
  },
  makePrimaryText: {
    fontSize: 12,
    textDecorationLine: 'underline',
  },
  deleteBtn: {
    padding: 6,
  },
  addForm: {
    marginTop: 12,
    marginBottom: 8,
  },
  formTitle: {
    marginBottom: 12,
  },
  formError: {
    fontSize: 13,
    marginBottom: 8,
  },
  checkboxContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginVertical: 16,
  },
  checkboxBox: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 10,
  },
  checkboxLabel: {
    flex: 1,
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
