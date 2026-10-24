import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { OnboardingStackParamList } from './types';
import { StepDetailsScreen } from '../screens/onboarding/StepDetailsScreen';
import { StepContactsScreen } from '../screens/onboarding/StepContactsScreen';
import { StepConditionsScreen } from '../screens/onboarding/StepConditionsScreen';
import { StepMedicationsScreen } from '../screens/onboarding/StepMedicationsScreen';
import { StepConsentScreen } from '../screens/onboarding/StepConsentScreen';
import { useTheme } from '../theme';

const Stack = createNativeStackNavigator<OnboardingStackParamList>();

export const OnboardingNavigator: React.FC = () => {
  const { colors } = useTheme();

  return (
    <Stack.Navigator
      initialRouteName="StepDetails"
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: colors.canvas },
        animation: 'slide_from_right',
      }}
    >
      <Stack.Screen name="StepDetails" component={StepDetailsScreen} />
      <Stack.Screen name="StepContacts" component={StepContactsScreen} />
      <Stack.Screen name="StepConditions" component={StepConditionsScreen} />
      <Stack.Screen name="StepMedications" component={StepMedicationsScreen} />
      <Stack.Screen name="StepConsent" component={StepConsentScreen} />
    </Stack.Navigator>
  );
};
