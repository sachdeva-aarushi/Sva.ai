import { Caregiver, EmergencyContact, Medication } from '../../types';

export const COMMON_CONDITIONS = [
  'diabetes',
  'high BP',
  'heart problem',
  'asthma',
  'kidney problem',
  'thyroid',
  'arthritis',
  'none',
] as const;

export const SEEDED_USER = {
  id: 'usr_mock_123',
  email: 'ramesh.sharma@example.in',
  fullName: 'Ramesh Sharma',
  age: 68,
  gender: 'male',
  city: 'Bengaluru',
  preferredLanguage: 'en',
};

export const SEEDED_CONTACTS: EmergencyContact[] = [
  {
    id: 'cnt_1',
    name: 'Ananya Sharma',
    phone: '+91 98450 12345',
    relation: 'Child',
    isPrimary: true,
  },
  {
    id: 'cnt_2',
    name: 'Dr. V. Rao',
    phone: '+91 98200 54321',
    relation: 'Doctor',
    isPrimary: false,
  },
];

export const SEEDED_MEDICATIONS: Medication[] = [
  {
    id: 'med_1',
    name: 'Metformin 500mg',
    dose: '1 tablet',
    frequency: 'Twice daily after meals',
  },
  {
    id: 'med_2',
    name: 'Telmisartan 40mg',
    dose: '1 tablet',
    frequency: 'Once daily morning',
  },
];

export const SEEDED_CAREGIVERS: Caregiver[] = [
  {
    id: 'cg_1',
    name: 'Sister Kavitha R.',
    reason: 'Geriatric nursing and diabetes monitoring specialist',
    languages: ['Kannada', 'English', 'Hindi'],
    distanceKm: 2.4,
    rating: 4.9,
    nextFreeSlot: 'Today, 4:30 PM',
    scoreBreakdown: {
      skill: 34,
      distance: 24,
      availability: 20,
      language: 10,
      rating: 10,
    },
  },
  {
    id: 'cg_2',
    name: 'Nurse Rajesh Kumar',
    reason: 'Post-op mobility, vitals recording and catheter care',
    languages: ['Hindi', 'English'],
    distanceKm: 3.8,
    rating: 4.8,
    nextFreeSlot: 'Today, 6:00 PM',
    scoreBreakdown: {
      skill: 32,
      distance: 22,
      availability: 18,
      language: 9,
      rating: 9,
    },
  },
  {
    id: 'cg_3',
    name: 'Nurse Marykutty Joseph',
    reason: 'Cardiac care and palliative home assistance',
    languages: ['Malayalam', 'English', 'Hindi'],
    distanceKm: 5.1,
    rating: 4.9,
    nextFreeSlot: 'Tomorrow, 9:00 AM',
    scoreBreakdown: {
      skill: 35,
      distance: 18,
      availability: 17,
      language: 10,
      rating: 10,
    },
  },
];
