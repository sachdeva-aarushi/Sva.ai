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
import { AuthStackParamList } from '../navigation/types';
import { useTheme } from '../theme';
import { Input } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { useAuthStore } from '../stores/authStore';
import { useOnboardingStore } from '../stores/onboardingStore';

type Props = NativeStackScreenProps<AuthStackParamList, 'SignUp'>;

export const SignUpScreen: React.FC<Props> = ({ navigation }) => {
  const { colors, typography, fontScale } = useTheme();
  const { t } = useTranslation();
  const signUp = useAuthStore((s) => s.signUp);
  const isLoading = useAuthStore((s) => s.isLoading);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errors, setErrors] = useState<{ email?: string; password?: string; confirm?: string; general?: string }>({});

  const validate = () => {
    const errs: typeof errors = {};
    const emailRegex = /^\S+@\S+\.\S+$/;
    if (!email.trim() || !emailRegex.test(email.trim())) {
      errs.email = t('auth.errInvalidEmail', 'Please enter a valid email.');
    }
    if (!password || password.length < 6) {
      errs.password = t('auth.errPasswordShort', 'Password must be at least 6 characters.');
    }
    if (password !== confirmPassword) {
      errs.confirm = t('auth.errPasswordMismatch', 'Passwords do not match.');
    }
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = async () => {
    if (!validate()) return;
    const res = await signUp(email.trim().toLowerCase(), password);
    if (res.error) {
      setErrors({ general: res.error });
    } else {
      const isOnboarded = useOnboardingStore.getState().isOnboarded;
      if (isOnboarded) {
        navigation.getParent<any>()?.navigate('Main');
      } else {
        navigation.getParent<any>()?.navigate('Onboarding');
      }
    }
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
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
              {t('auth.signUpTitle', 'Create account')}
            </Text>
            <Text
              style={[
                styles.subtitle,
                {
                  color: colors.muted,
                  fontSize: 15 * fontScale,
                  fontFamily: typography.fonts.sans,
                },
              ]}
            >
              Enter your email to get started with home care.
            </Text>
          </View>

          {errors.general ? (
            <View style={[styles.errorBanner, { borderColor: colors.callRed }]}>
              <Text style={[styles.generalErrorText, { color: colors.callRed }]}>
                {errors.general}
              </Text>
            </View>
          ) : null}

          <Input
            label={t('auth.email', 'Email address')}
            value={email}
            onChangeText={(txt) => {
              setEmail(txt);
              if (errors.email) setErrors((e) => ({ ...e, email: undefined }));
            }}
            placeholder="name@example.in"
            keyboardType="email-address"
            autoCapitalize="none"
            autoCorrect={false}
            error={errors.email}
          />

          <Input
            label={t('auth.password', 'Password')}
            value={password}
            onChangeText={(txt) => {
              setPassword(txt);
              if (errors.password) setErrors((e) => ({ ...e, password: undefined }));
            }}
            placeholder="At least 6 characters"
            secureTextEntry
            error={errors.password}
          />

          <Input
            label={t('auth.confirmPassword', 'Confirm password')}
            value={confirmPassword}
            onChangeText={(txt) => {
              setConfirmPassword(txt);
              if (errors.confirm) setErrors((e) => ({ ...e, confirm: undefined }));
            }}
            placeholder="Re-enter password"
            secureTextEntry
            error={errors.confirm}
          />

          <View style={styles.actionContainer}>
            <Button
              label={t('auth.continue', 'Get started')}
              variant="primary"
              loading={isLoading}
              onPress={handleSubmit}
            />

            <Button
              label={t('auth.alreadyAccount', 'Already have an account? Sign in')}
              variant="text"
              onPress={() => navigation.navigate('SignIn')}
              style={{ marginTop: 12 }}
            />
          </View>
        </ScrollView>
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
    paddingVertical: 24,
    justifyContent: 'center',
    flexGrow: 1,
  },
  header: {
    marginBottom: 24,
  },
  title: {
    marginBottom: 8,
  },
  subtitle: {
    lineHeight: 22,
  },
  errorBanner: {
    padding: 12,
    borderWidth: 1,
    borderRadius: 16,
    marginBottom: 16,
  },
  generalErrorText: {
    fontSize: 14,
  },
  actionContainer: {
    marginTop: 12,
  },
});
