export type UrgencyLevel = 'routine' | 'same-day' | 'immediate' | 'emergency';

export type IntakeChannel = 'voice' | 'whatsapp' | 'web' | 'app';

export type SupportedLanguage = 'Hindi' | 'Bhojpuri' | 'Hinglish' | 'Tamil' | 'Punjabi' | 'English';

export type VisitStatus = 'confirmed' | 'on_the_way' | 'arrived' | 'done';

export type CaseRequestStatus = 'matched' | 'accepted' | 'declined' | 'en_route' | 'arrived' | 'completed';

export interface Symptom {
  id: string;
  name: string;
  severity: 'mild' | 'moderate' | 'severe';
  duration?: string;
  location?: string;
}

export interface TriageResult {
  careType: string;
  urgency: UrgencyLevel;
  redFlags: string[];
  reasoning: string;
  confidence: number;
}

export interface MatchScoreBreakdown {
  skill: number;        // weight: 0.35
  distance: number;     // weight: 0.25
  availability: number; // weight: 0.20
  language: number;     // weight: 0.10
  rating: number;       // weight: 0.10
}

export interface MatchResult {
  score: number;
  scoreBreakdown: MatchScoreBreakdown;
  reason: string;
}

export interface TranscriptSnippet {
  id: string;
  speaker: 'patient' | 'system' | 'coordinator';
  original: string;
  english: string;
  timestamp: string;
}

export interface CaregiverCase {
  id: string;
  caseNumber: string;
  patientName: string;
  patientAge: number;
  patientGender: 'male' | 'female' | 'other';
  phone: string;
  address: string;
  area: string;
  city: string;
  lat: number;
  lng: number;
  distanceKm: number;
  scheduledTime: string;
  status: CaseRequestStatus;
  symptoms: Symptom[];
  triage: TriageResult;
  match: MatchResult;
  transcript: TranscriptSnippet[];
  slaSecondsRemaining: number;
  priceInr: number;
  createdAt: string;
  declineReason?: string;
  notes?: string[];
  pastSimilarCasesCount?: number;
}

export interface CaregiverVisit {
  id: string;
  caseId: string;
  patientName: string;
  patientAge: number;
  phone: string;
  address: string;
  area: string;
  city: string;
  scheduledTime: string;
  status: VisitStatus;
  careType: string;
  priceInr: number;
  distanceKm: number;
  notes?: string;
  lat: number;
  lng: number;
  orderIndex: number;
}

export interface CaregiverProfile {
  id: string;
  name: string;
  role: string;
  qualification: string;
  phone: string;
  city: string;
  area: string;
  serviceRadiusKm: number;
  rating: number;
  reviewCount: number;
  languages: SupportedLanguage[];
  skills: string[];
  verified: boolean;
  photoUrl?: string;
  visitsCompletedCount: number;
  repeatPatientsCount: number;
  onTimeRatePct: number;
}

export interface AreaAlert {
  id: string;
  area: string;
  district: string;
  title: string;
  type: 'dengue' | 'heatstroke' | 'respiratory' | 'flu';
  severity: 'moderate' | 'high' | 'critical';
  advice: string;
  activeSince: string;
  acknowledged: boolean;
  caseVolumeIncreasePct: number;
}

export interface CaregiverDashboardMetrics {
  visitsToday: number;
  requestsWaiting: number;
  avgResponseTimeSeconds: number;
  visitsThisWeek: number;
  myRating: number;
  dailyVisits: Array<{
    day: string;
    visits: number;
    completed: number;
  }>;
  visitTypes: Array<{
    name: string;
    count: number;
    percentage: number;
  }>;
  urgencyMix: Array<{
    urgency: UrgencyLevel;
    label: string;
    count: number;
    percentage: number;
  }>;
  sparklines: {
    visitsToday: number[];
    requestsWaiting: number[];
    avgResponseTime: number[];
    visitsThisWeek: number[];
    rating: number[];
  };
}

export interface PlatformEvent {
  eventType: 'request_received' | 'request_accepted' | 'request_declined' | 'visit_started' | 'visit_completed' | 'emergency_raised';
  channel: IntakeChannel;
  language: SupportedLanguage;
  sessionId: string;
  timestamp: string;
  metadata?: Record<string, unknown>;
}
