export const CITIES = ['Lucknow', 'Gorakhpur', 'Delhi', 'Patna'] as const;

export const LANGUAGES = [
  'Hindi',
  'Bhojpuri',
  'Hinglish',
  'Tamil',
  'Punjabi',
  'English',
] as const;

export const CHANNELS = ['voice', 'whatsapp', 'web', 'app'] as const;

export const CARE_TYPES = [
  'Elderly Bedside Care',
  'Post-Surgical Nursing',
  'Palliative Support',
  'Chronic Wound Dressing',
  'Physiotherapy & Rehab',
  'IV Infusion & Injection',
  'Emergency Hospital Transfer',
] as const;

export const SCORE_WEIGHTS = {
  skill: 0.35,
  distance: 0.25,
  availability: 0.20,
  language: 0.10,
  rating: 0.10,
} as const;

export const SLA_TARGET_SECONDS = 60;
