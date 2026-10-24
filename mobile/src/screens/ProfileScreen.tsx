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
import { ArrowLeft, Trash2, Plus, Check } from 'lucide-react-native';
import { RootStackParamList } from '../navigation/types';
import { useTheme } from '../theme';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input } from '../components/ui/Input';
import { Chip } from '../components/ui/Chip';
import { useOnboardingStore } from '../stores/onboardingStore';
import { useAuthStore } from '../stores/authStore';

type Props = NativeStackScreenProps<RootStackParamList, 'Profile'>;

export const ProfileScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const {
    details,
    contacts,
    addContact,
    deleteContact,
    setPrimaryContact,
    healthIssues,
    medications,
  } = useOnboardingStore();
  const signOut = useAuthStore((s) => s.signOut);

  const [showAddForm, setShowAddForm] = useState(false);
  const [newName, setNewName] = useState('');
  const [newPhone, setNewPhone] = useState('');
  const [newRelation, setNewRelation] = useState('Child');
  const [hasConfirmed, setHasConfirmed] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const validatePhone = (num: string) => {
    const cleaned = num.replace(/\s+/g, '');
    const indianRegex = /^(\+91)?[6-9]\d{9}$/;
    return indianRegex.test(cleaned);
  };

  const handleSaveContact = () => {
    if (!newName.trim()) {
      setFormError('Please enter contact name.');
      return;
    }
    if (!validatePhone(newPhone.trim())) {
      setFormError('Enter a valid 10-digit Indian phone number.');
      return;
    }
    if (!hasConfirmed) {
      setFormError('Please confirm the person knows they are added.');
      return;
    }

    const formatted = newPhone.startsWith('+91') ? newPhone.trim() : '+91 ' + newPhone.trim();
    addContact({
      name: newName.trim(),
      phone: formatted,
      relation: newRelation.trim() || 'Family',
      isPrimary: contacts.length === 0,
    });

    setNewName('');
    setNewPhone('');
    setNewRelation('Child');
    setHasConfirmed(false);
    setFormError(null);
    setShowAddForm(false);
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      {/* Top Header */}
      <View style={[styles.header, { borderBottomColor: colors.border }]}>
        <Pressable
          onPress={() => navigation.goBack()}
          accessibilityRole="button"
          accessibilityLabel="Go back"
          style={[styles.backBtn, { backgroundColor: colors.fillSoft }]}
        >
          <ArrowLeft size={18} color={colors.text} />
        </Pressable>
        <Text
          style={[
            styles.headerTitle,
            {
              color: colors.text,
              fontFamily: typography.fonts.sansSemiBold,
            },
          ]}
        >
          Profile
        </Text>
        <View style={{ width: 36 }} />
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
        {/* User Details Card */}
        <Card style={styles.card}>
          <Text
            style={[
              styles.sectionTitle,
              {
                color: colors.text,
                fontFamily: typography.fonts.serifItalic,
                fontSize: 22 * fontScale,
              },
            ]}
          >
            {details.fullName || 'User Profile'}
          </Text>
          <Text style={[styles.detailLine, { color: colors.muted, fontSize: 14 * fontScale }]}>
            {details.age ? `${details.age} years old` : 'Age not specified'} • {details.gender || 'Not specified'}
          </Text>
          <Text style={[styles.detailLine, { color: colors.muted, fontSize: 14 * fontScale }]}>
            City: {details.city || 'Bengaluru'}
          </Text>
          <Text style={[styles.detailLine, { color: colors.muted, fontSize: 14 * fontScale }]}>
            Language: {details.preferredLanguage === 'hi' ? 'हिन्दी (Hindi)' : 'English'}
          </Text>
        </Card>

        {/* Emergency Contacts Section */}
        <View style={styles.sectionHeaderRow}>
          <Text
            style={[
              styles.sectionHeading,
              {
                color: colors.text,
                fontSize: 18 * fontScale,
                fontFamily: typography.fonts.serifItalic,
              },
            ]}
          >
            Emergency Contacts ({contacts.length}/3)
          </Text>

          {contacts.length < 3 && !showAddForm && (
            <Pressable
              onPress={() => setShowAddForm(true)}
              style={[styles.addContactBtn, { backgroundColor: colors.fillSoft }]}
            >
              <Plus size={14} color={colors.text} style={{ marginRight: 4 }} />
              <Text
                style={[
                  styles.addContactBtnText,
                  {
                    color: colors.text,
                    fontSize: 13 * fontScale,
                    fontFamily: typography.fonts.sansMedium,
                  },
                ]}
              >
                Add contact
              </Text>
            </Pressable>
          )}
        </View>

        {/* List of Contacts */}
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
                <Text style={[styles.contactInfo, { color: colors.muted, fontSize: 13 * fontScale }]}>
                  {contact.relation} • {contact.phone}
                </Text>
              </View>

              <View style={styles.contactActionCol}>
                {!contact.isPrimary && (
                  <Pressable
                    onPress={() => setPrimaryContact(contact.id)}
                    style={styles.makePrimaryPressable}
                  >
                    <Text style={[styles.makePrimaryText, { color: colors.muted }]}>
                      Set primary
                    </Text>
                  </Pressable>
                )}
                {contacts.length > 1 && (
                  <Pressable
                    onPress={() => deleteContact(contact.id)}
                    accessibilityLabel="Remove contact"
                    style={styles.deletePressable}
                  >
                    <Trash2 size={16} color={colors.callRed} />
                  </Pressable>
                )}
              </View>
            </View>
          </Card>
        ))}

        {/* Add Contact Form */}
        {showAddForm && (
          <Card style={styles.addFormCard}>
            <Text
              style={[
                styles.addFormTitle,
                {
                  color: colors.text,
                  fontSize: 16 * fontScale,
                  fontFamily: typography.fonts.sansMedium,
                },
              ]}
            >
              Add new emergency contact
            </Text>

            {formError ? (
              <Text style={[styles.formErrorText, { color: colors.callRed }]}>{formError}</Text>
            ) : null}

            <Input
              label="Contact name"
              value={newName}
              onChangeText={setNewName}
              placeholder="e.g. Ananya Sharma"
            />
            <Input
              label="Phone number (+91)"
              value={newPhone}
              onChangeText={setNewPhone}
              placeholder="e.g. 9845012345"
              keyboardType="phone-pad"
            />
            <Input
              label="Relation"
              value={newRelation}
              onChangeText={setNewRelation}
              placeholder="e.g. Child, Spouse, Doctor"
            />

            <Pressable
              onPress={() => setHasConfirmed(!hasConfirmed)}
              style={styles.confirmCheckboxRow}
            >
              <View
                style={[
                  styles.checkbox,
                  {
                    borderColor: hasConfirmed ? colors.ink : colors.border,
                    backgroundColor: hasConfirmed ? colors.ink : 'transparent',
                  },
                ]}
              >
                {hasConfirmed && <Check size={12} color={colors.inkContrast} strokeWidth={3} />}
              </View>
              <Text style={[styles.checkboxLabel, { color: colors.text, fontSize: 13 * fontScale }]}>
                This person knows I have added them.
              </Text>
            </Pressable>

            <View style={styles.formButtonRow}>
              <Button
                label="Cancel"
                variant="outline"
                onPress={() => {
                  setShowAddForm(false);
                  setFormError(null);
                }}
                style={{ flex: 1, marginRight: 6 }}
              />
              <Button
                label="Save contact"
                variant="primary"
                onPress={handleSaveContact}
                style={{ flex: 1, marginLeft: 6 }}
              />
            </View>
          </Card>
        )}

        {/* Health Conditions Summary */}
        <Card style={styles.card}>
          <Text
            style={[
              styles.sectionTitle,
              {
                color: colors.text,
                fontFamily: typography.fonts.serifItalic,
                fontSize: 18 * fontScale,
                marginBottom: 8,
              },
            ]}
          >
            Health Issues
          </Text>
          {healthIssues.length > 0 ? (
            <View style={styles.chipWrap}>
              {healthIssues.map((issue) => (
                <Chip key={issue} label={issue} selected={false} />
              ))}
            </View>
          ) : (
            <Text style={{ color: colors.muted }}>No ongoing health conditions logged.</Text>
          )}
        </Card>

        {/* Medications Summary */}
        <Card style={styles.card}>
          <Text
            style={[
              styles.sectionTitle,
              {
                color: colors.text,
                fontFamily: typography.fonts.serifItalic,
                fontSize: 18 * fontScale,
                marginBottom: 8,
              },
            ]}
          >
            Current Medications
          </Text>
          {medications.length > 0 ? (
            medications.map((m) => (
              <View key={m.id} style={styles.medRow}>
                <Text style={[{ color: colors.text, fontFamily: typography.fonts.sansMedium }]}>
                  {m.name}
                </Text>
                <Text style={[{ color: colors.muted, fontSize: 13 }]}>
                  {m.dose} • {m.frequency}
                </Text>
              </View>
            ))
          ) : (
            <Text style={{ color: colors.muted }}>No daily medications added.</Text>
          )}
        </Card>

        {/* Actions */}
        <View style={styles.footerActions}>
          <Button
            label="Back to Chat"
            variant="secondary"
            onPress={() => navigation.navigate('Main')}
            style={{ marginBottom: 12 }}
          />
          <Button
            label="Sign out"
            variant="destructive"
            onPress={async () => {
              await signOut();
              navigation.navigate('Landing');
            }}
          />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    height: 56,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderBottomWidth: 1,
  },
  backBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerTitle: {
    fontSize: 18,
  },
  scrollContent: {
    paddingHorizontal: 16,
    paddingVertical: 20,
    paddingBottom: 40,
  },
  card: {
    marginBottom: 16,
  },
  sectionTitle: {
    marginBottom: 6,
  },
  detailLine: {
    marginBottom: 4,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: 8,
    marginBottom: 12,
  },
  sectionHeading: {
    letterSpacing: -0.2,
  },
  addContactBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 9999,
  },
  addContactBtnText: {},
  contactCard: {
    marginBottom: 10,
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
  contactInfo: {
    marginTop: 4,
  },
  contactActionCol: {
    alignItems: 'flex-end',
    justifyContent: 'center',
  },
  makePrimaryPressable: {
    paddingVertical: 4,
    marginBottom: 4,
  },
  makePrimaryText: {
    fontSize: 12,
    textDecorationLine: 'underline',
  },
  deletePressable: {
    padding: 6,
  },
  addFormCard: {
    marginBottom: 16,
    padding: 16,
  },
  addFormTitle: {
    marginBottom: 12,
  },
  formErrorText: {
    fontSize: 13,
    marginBottom: 8,
  },
  confirmCheckboxRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
    marginTop: 4,
  },
  checkbox: {
    width: 20,
    height: 20,
    borderRadius: 5,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 8,
  },
  checkboxLabel: {
    flex: 1,
  },
  formButtonRow: {
    flexDirection: 'row',
  },
  chipWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  medRow: {
    paddingVertical: 6,
    borderBottomWidth: 0.5,
    borderBottomColor: '#E3E3DF22',
  },
  footerActions: {
    marginTop: 16,
  },
});
