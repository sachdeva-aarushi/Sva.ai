import { NavigatorScreenParams } from '@react-navigation/native';

export type AuthStackParamList = {
  Landing: undefined;
  SignUp: undefined;
  SignIn: undefined;
};

export type OnboardingStackParamList = {
  StepDetails: undefined;
  StepContacts: undefined;
  StepConditions: undefined;
  StepMedications: undefined;
  StepConsent: undefined;
};

export type RootStackParamList = {
  Landing: undefined;
  Auth: NavigatorScreenParams<AuthStackParamList>;
  Onboarding: NavigatorScreenParams<OnboardingStackParamList>;
  Main: undefined;
  Profile: undefined;
};
