export type Gender = 'female' | 'male' | 'other' | 'prefer_not_to_say';
export type Relation = 'Mother' | 'Father' | 'Spouse' | 'Child' | 'Sibling' | 'Friend' | 'Doctor' | 'Other';
export type PreferredLanguage = 'en' | 'hi';
export type FlagLevel = 'none' | 'attention' | 'extreme';
export type UrgencyLevel = 'routine' | 'same_day' | 'immediate';

export interface UserProfile {
  id: string;
  fullName: string;
  age: number | null;
  gender: Gender | '';
  city: string;
  preferredLanguage: PreferredLanguage;
  createdAt: string;
  updatedAt: string;
}

export interface EmergencyContact {
  id: string;
  name: string;
  phone: string;
  relation: Relation | string;
  isPrimary: boolean;
}

export interface HealthCondition {
  id: string;
  name: string;
  isCustom?: boolean;
}

export interface Medication {
  id: string;
  name: string;
  dose: string;
  frequency: string;
}

export interface ConsentRecord {
  id: string;
  userId: string;
  agreed: boolean;
  timestamp: string;
  policyVersion: string;
}

export interface Caregiver {
  id: string;
  name: string;
  reason: string;
  languages: string[];
  distanceKm: number;
  rating: number;
  nextFreeSlot: string;
  scoreBreakdown: {
    skill: number; // out of 35
    distance: number; // out of 25
    availability: number; // out of 20
    language: number; // out of 10
    rating: number; // out of 10
  };
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'agent' | 'system';
  content: string;
  timestamp: string;
  flag?: FlagLevel;
  flagReason?: string;
  inlineCard?: {
    type: 'triage' | 'caregiver_ready';
    title: string;
    description: string;
    buttonLabel: string;
    action: 'open_caregivers' | 'open_emergency';
  };
}
