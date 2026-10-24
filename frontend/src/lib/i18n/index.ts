import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

const resources = {
  en: {
    translation: {
      appName: 'sva.ai',
      tagline: 'Care navigation',
      dashboard: 'Overview',
      cases: 'Cases',
      bookings: 'Bookings',
      caregivers: 'Caregivers',
      followups: 'Follow-ups',
      analytics: 'Analytics',
      alerts: 'Outbreaks',
      developers: 'API',
      settings: 'Settings',
      urgentCases: 'urgent cases',
      simulateCall: 'Simulate call',
      emergencyTakeover: 'Emergency 108',
      call108: 'Call 108',
      routine: 'Routine',
      sameday: 'Same-day',
      immediate: 'Immediate',
      emergency: 'Emergency',
      searchPlaceholder: 'Search cases, bookings, caregivers...',
      emptyQueue: 'No pending cases',
      emptyChart: 'No data available',
      offlineMessage: 'Working offline. Synchronizing changes...',
      largeTextToggle: 'Large text',
    },
  },
  hi: {
    translation: {
      appName: 'स्व.ai',
      tagline: 'केयर नेविगेशन',
      dashboard: 'अवलोकन',
      cases: 'केस सूची',
      bookings: 'बुकिंग्स',
      caregivers: 'केयरगिवर्स',
      followups: 'फॉलो-अप',
      analytics: 'एनालिटिक्स',
      alerts: 'प्रकोप अलर्ट',
      developers: 'एपीआई',
      settings: 'सेटिंग्स',
      urgentCases: 'अति-आवश्यक केस',
      simulateCall: 'कॉल अनुकरण',
      emergencyTakeover: 'आपातकालीन 108',
      call108: '108 कॉल करें',
      routine: 'सामान्य',
      sameday: 'आज ही',
      immediate: 'तत्काल',
      emergency: 'आपातकालीन',
      searchPlaceholder: 'केस, बुकिंग या केयरगिवर खोजें...',
      emptyQueue: 'कोई लंबित केस नहीं',
      emptyChart: 'डेटा उपलब्ध नहीं है',
      offlineMessage: 'ऑफ़लाइन मोड। बदलाव सिंक हो रहे हैं...',
      largeTextToggle: 'बड़ा टेक्स्ट',
    },
  },
};

i18n.use(initReactI18next).init({
  resources,
  lng: 'en',
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
});

export default i18n;
