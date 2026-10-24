import React, { useState, useRef, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  Pressable,
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Keyboard,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import Animated, {
  useSharedValue,
  useAnimatedStyle,
  withRepeat,
  withTiming,
  withSequence,
  Easing,
  useReducedMotion,
} from 'react-native-reanimated';
import { Menu, Sun, Moon, Phone, Square, ArrowUp, Mic, User } from 'lucide-react-native';
import { RootStackParamList } from '../navigation/types';
import { useTheme } from '../theme';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { useAuthStore } from '../stores/authStore';
import { useSettingsStore } from '../stores/settingsStore';
import { useOnboardingStore } from '../stores/onboardingStore';
import { ChatMessage } from '../types';

export const MainScreen: React.FC = () => {
  const navigation = useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const { colors, typography, fontScale, isDark } = useTheme();
  const { details } = useOnboardingStore();
  const { setTheme } = useSettingsStore();
  const signOut = useAuthStore((s) => s.signOut);
  const resetOnboarding = useOnboardingStore((s) => s.resetOnboarding);
  const reducedMotion = useReducedMotion();

  const [inputMessage, setInputMessage] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isVoiceActive, setIsVoiceActive] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<'Listening' | 'Thinking' | 'Speaking' | null>(null);
  const [showDrawerMenu, setShowDrawerMenu] = useState(false);
  const [isInputFocused, setIsInputFocused] = useState(false);
  const [isKeyboardVisible, setIsKeyboardVisible] = useState(false);

  const flatListRef = useRef<FlatList>(null);

  // Breathing pulse for floating call button
  const pulseScale = useSharedValue(1);
  const pulseOpacity = useSharedValue(0.3);
  const buttonScale = useSharedValue(1);

  useEffect(() => {
    const showSub = Keyboard.addListener('keyboardDidShow', () => setIsKeyboardVisible(true));
    const hideSub = Keyboard.addListener('keyboardDidHide', () => setIsKeyboardVisible(false));
    return () => {
      showSub.remove();
      hideSub.remove();
    };
  }, []);

  useEffect(() => {
    if (!reducedMotion) {
      pulseScale.value = withRepeat(
        withSequence(
          withTiming(1.22, { duration: 1800, easing: Easing.inOut(Easing.ease) }),
          withTiming(1, { duration: 1800, easing: Easing.inOut(Easing.ease) })
        ),
        -1,
        true
      );
      pulseOpacity.value = withRepeat(
        withSequence(
          withTiming(0.1, { duration: 1800, easing: Easing.inOut(Easing.ease) }),
          withTiming(0.4, { duration: 1800, easing: Easing.inOut(Easing.ease) })
        ),
        -1,
        true
      );
    }
  }, [reducedMotion]);

  const animatedPulseStyle = useAnimatedStyle(() => ({
    transform: [{ scale: pulseScale.value }],
    opacity: pulseOpacity.value,
  }));

  const animatedCallBtnStyle = useAnimatedStyle(() => ({
    transform: [{ scale: buttonScale.value }],
  }));

  const toggleTheme = () => {
    setTheme(isDark ? 'light' : 'dark');
  };

  const handleSendText = () => {
    const text = inputMessage.trim();
    if (!text) return;

    const userMsg: ChatMessage = {
      id: 'msg_' + Date.now(),
      sender: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    const newMsgs = [...messages, userMsg];
    setMessages(newMsgs);
    setInputMessage('');

    const lower = text.toLowerCase();
    const isExtreme = lower.includes('chest pain') || lower.includes('unconscious') || lower.includes('heart attack') || lower.includes('cannot breathe');
    const isAttention = lower.includes('fever') || lower.includes('bp') || lower.includes('sugar') || lower.includes('caregiver') || lower.includes('nurse') || lower.includes('wound');

    setTimeout(() => {
      let agentMsg: ChatMessage;
      if (isExtreme) {
        agentMsg = {
          id: 'msg_' + (Date.now() + 1),
          sender: 'agent',
          content: 'This requires immediate medical attention. We are connecting you with emergency services and informing your emergency contacts.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          flag: 'extreme',
          flagReason: 'Critical symptoms identified',
          inlineCard: {
            type: 'triage',
            title: 'Immediate assistance required',
            description: 'Emergency response activated. Call 108 immediately.',
            buttonLabel: 'Call 108 now',
            action: 'open_emergency',
          },
        };
      } else if (isAttention) {
        agentMsg = {
          id: 'msg_' + (Date.now() + 1),
          sender: 'agent',
          content: 'I understand your concern. We have informed your primary emergency contact and found verified caregivers nearby who can visit your home.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          flag: 'attention',
          flagReason: 'Caregiver visit recommended',
          inlineCard: {
            type: 'caregiver_ready',
            title: 'Nearby Caregivers Ready',
            description: '3 qualified nurses are available in your area today.',
            buttonLabel: 'View caregivers',
            action: 'open_caregivers',
          },
        };
      } else {
        agentMsg = {
          id: 'msg_' + (Date.now() + 1),
          sender: 'agent',
          content: `Thank you for sharing, ${details.fullName || 'there'}. I have noted this in your health log. How long have you felt this way?`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
      }
      setMessages((prev) => [...prev, agentMsg]);
      flatListRef.current?.scrollToEnd({ animated: true });
    }, 600);
  };

  const handleToggleVoice = () => {
    if (!isVoiceActive) {
      setIsVoiceActive(true);
      setVoiceStatus('Listening');
      if (!reducedMotion) {
        buttonScale.value = withTiming(1.08, { duration: 180 });
      }
      setTimeout(() => {
        setVoiceStatus('Thinking');
        setTimeout(() => {
          setVoiceStatus('Speaking');
          const voiceUserMsg: ChatMessage = {
            id: 'msg_v_' + Date.now(),
            sender: 'user',
            content: 'I need someone to help monitor blood pressure at home today.',
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          };
          const voiceAgentMsg: ChatMessage = {
            id: 'msg_v_' + (Date.now() + 1),
            sender: 'agent',
            content: 'I have found Sister Kavitha nearby. She is available at 4:30 PM today for a home visit.',
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            flag: 'attention',
            inlineCard: {
              type: 'caregiver_ready',
              title: 'Caregiver matched',
              description: 'Sister Kavitha R. (2.4 km away)',
              buttonLabel: 'Consult now',
              action: 'open_caregivers',
            },
          };
          setMessages((prev) => [...prev, voiceUserMsg, voiceAgentMsg]);
          setIsVoiceActive(false);
          setVoiceStatus(null);
          if (!reducedMotion) {
            buttonScale.value = withTiming(1, { duration: 180 });
          }
        }, 1200);
      }, 1500);
    } else {
      setIsVoiceActive(false);
      setVoiceStatus(null);
      if (!reducedMotion) {
        buttonScale.value = withTiming(1, { duration: 180 });
      }
    }
  };

  // Hide the call button when user is typing in chat box
  const shouldHideCallButton = isInputFocused || isKeyboardVisible;

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: colors.canvas }]}>
      {/* Top Header */}
      <View style={[styles.topBar, { borderBottomColor: colors.border }]}>
        <Pressable
          onPress={() => setShowDrawerMenu(!showDrawerMenu)}
          accessibilityRole="button"
          accessibilityLabel="Open menu"
          style={[styles.iconButton, { backgroundColor: colors.fillSoft }]}
        >
          <Menu size={18} color={colors.text} />
        </Pressable>

        <Text
          style={[
            styles.brandTitle,
            {
              color: colors.text,
              fontFamily: typography.fonts.sansSemiBold,
            },
          ]}
        >
          sva.ai
        </Text>

        <Pressable
          onPress={toggleTheme}
          accessibilityRole="button"
          accessibilityLabel="Toggle theme"
          style={[styles.iconButton, { backgroundColor: colors.fillSoft }]}
        >
          {isDark ? <Sun size={18} color={colors.text} /> : <Moon size={18} color={colors.text} />}
        </Pressable>
      </View>

      {/* Drawer Menu Dropdown */}
      {showDrawerMenu && (
        <Card style={styles.menuDropdown}>
          <Pressable
            onPress={() => {
              setShowDrawerMenu(false);
              navigation.navigate('Profile');
            }}
            style={styles.profileRow}
          >
            <View style={[styles.profileAvatar, { backgroundColor: colors.fillSoft }]}>
              <User size={18} color={colors.text} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={[styles.menuUser, { color: colors.text, fontFamily: typography.fonts.sansMedium }]}>
                {details.fullName || 'User Profile'}
              </Text>
              <Text style={[styles.menuCity, { color: colors.muted }]}>
                View & Edit Emergency Contacts →
              </Text>
            </View>
          </Pressable>

          <Button
            label="Open Profile & Contacts"
            variant="primary"
            onPress={() => {
              setShowDrawerMenu(false);
              navigation.navigate('Profile');
            }}
            style={{ marginBottom: 10 }}
          />

          <Button
            label="Reset Onboarding (Dev)"
            variant="outline"
            onPress={() => {
              setShowDrawerMenu(false);
              resetOnboarding();
              navigation.navigate('Landing');
            }}
            style={{ marginBottom: 10 }}
          />

          <Button
            label="Sign out"
            variant="destructive"
            onPress={async () => {
              setShowDrawerMenu(false);
              await signOut();
              navigation.navigate('Landing');
            }}
          />
        </Card>
      )}

      {/* Responsive Chat Thread */}
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={{ flex: 1 }}
      >
        <FlatList
          ref={flatListRef}
          data={messages}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.chatThreadContent}
          keyboardShouldPersistTaps="handled"
          ListEmptyComponent={
            <View style={styles.emptyStateContainer}>
              <Text
                style={[
                  styles.emptyGreeting,
                  {
                    color: colors.text,
                    fontFamily: typography.fonts.serifItalic,
                    fontSize: 34 * fontScale,
                  },
                ]}
              >
                How can I help?
              </Text>
              <Text
                style={[
                  styles.emptySubtitle,
                  {
                    color: colors.muted,
                    fontSize: 16 * fontScale,
                    fontFamily: typography.fonts.sans,
                  },
                ]}
              >
                Tell us what happened or how you are feeling.
              </Text>
            </View>
          }
          renderItem={({ item }) => {
            if (item.sender === 'user') {
              return (
                <View style={styles.userMessageRow}>
                  <View
                    style={[
                      styles.userBubble,
                      {
                        backgroundColor: colors.fillSoft,
                        borderRadius: 24,
                      },
                    ]}
                  >
                    <Text
                      style={[
                        styles.messageText,
                        {
                          color: colors.text,
                          fontSize: 15 * fontScale,
                          fontFamily: typography.fonts.sans,
                        },
                      ]}
                    >
                      {item.content}
                    </Text>
                  </View>
                </View>
              );
            }

            return (
              <View style={styles.agentMessageRow}>
                <View
                  style={[
                    styles.agentBubble,
                    {
                      backgroundColor: colors.surface,
                      borderColor: colors.border,
                      borderWidth: 1,
                      borderRadius: 24,
                    },
                  ]}
                >
                  <Text
                    style={[
                      styles.messageText,
                      {
                        color: colors.text,
                        fontSize: 15 * fontScale,
                        fontFamily: typography.fonts.sans,
                      },
                    ]}
                  >
                    {item.content}
                  </Text>

                  {item.inlineCard && (
                    <Card style={styles.inlineCard}>
                      <Text
                        style={[
                          styles.inlineCardTitle,
                          {
                            color: colors.text,
                            fontFamily: typography.fonts.serifItalic,
                            fontSize: 18 * fontScale,
                          },
                        ]}
                      >
                        {item.inlineCard.title}
                      </Text>
                      <Text
                        style={[
                          styles.inlineCardDesc,
                          {
                            color: colors.muted,
                            fontSize: 14 * fontScale,
                          },
                        ]}
                      >
                        {item.inlineCard.description}
                      </Text>
                      <Button
                        label={item.inlineCard.buttonLabel}
                        variant="primary"
                        onPress={() => {}}
                        style={{ marginTop: 12 }}
                      />
                    </Card>
                  )}
                </View>
              </View>
            );
          }}
        />

        {/* Floating Call Button: centered horizontally, disappears when typing */}
        {!shouldHideCallButton && (
          <View style={styles.callButtonWrapper}>
            <Animated.View
              pointerEvents="none"
              style={[
                styles.breathingRing,
                {
                  borderColor: colors.callRed,
                },
                animatedPulseStyle,
              ]}
            />

            <Animated.View style={animatedCallBtnStyle}>
              <Pressable
                onPress={handleToggleVoice}
                accessibilityRole="button"
                accessibilityLabel={isVoiceActive ? 'Stop talking' : 'Start talking'}
                style={[
                  styles.floatingCallButton,
                  {
                    backgroundColor: colors.callRed,
                  },
                ]}
              >
                {isVoiceActive ? (
                  <Square size={24} color="#FFFFFF" fill="#FFFFFF" />
                ) : (
                  <Phone size={26} color="#FFFFFF" />
                )}
              </Pressable>
            </Animated.View>

            {isVoiceActive && voiceStatus && (
              <Text
                style={[
                  styles.voiceStatusText,
                  {
                    color: colors.text,
                    fontFamily: typography.fonts.sansMedium,
                    fontSize: 13 * fontScale,
                  },
                ]}
              >
                {voiceStatus}
              </Text>
            )}
          </View>
        )}

        {/* Composer */}
        <View style={[styles.composerContainer, { borderTopColor: colors.border, backgroundColor: colors.canvas }]}>
          <View
            style={[
              styles.composerPill,
              {
                backgroundColor: colors.surfaceSoft,
                borderColor: isInputFocused ? colors.text : colors.border,
              },
            ]}
          >
            <TextInput
              value={inputMessage}
              onChangeText={setInputMessage}
              onFocus={() => setIsInputFocused(true)}
              onBlur={() => setIsInputFocused(false)}
              placeholder="Ask anything or describe symptoms..."
              placeholderTextColor={colors.muted}
              multiline
              maxLength={500}
              style={[
                styles.composerInput,
                {
                  color: colors.text,
                  fontSize: 15 * fontScale,
                  fontFamily: typography.fonts.sans,
                },
              ]}
            />

            <Pressable
              onPress={handleToggleVoice}
              accessibilityRole="button"
              accessibilityLabel="Microphone"
              style={styles.micIconBtn}
            >
              <Mic size={20} color={colors.muted} />
            </Pressable>

            <Pressable
              onPress={handleSendText}
              disabled={!inputMessage.trim()}
              accessibilityRole="button"
              accessibilityLabel="Send message"
              style={[
                styles.sendButton,
                {
                  backgroundColor: colors.ink,
                  opacity: inputMessage.trim() ? 1 : 0.4,
                },
              ]}
            >
              <ArrowUp size={16} color={colors.inkContrast} strokeWidth={2.5} />
            </Pressable>
          </View>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  topBar: {
    height: 56,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderBottomWidth: 1,
  },
  brandTitle: {
    fontSize: 18,
    letterSpacing: -0.4,
  },
  iconButton: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  menuDropdown: {
    marginHorizontal: 16,
    marginTop: 8,
    padding: 16,
    zIndex: 50,
  },
  profileRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 14,
  },
  profileAvatar: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 10,
  },
  menuUser: {
    fontSize: 15,
  },
  menuCity: {
    fontSize: 12,
    marginTop: 2,
  },
  chatThreadContent: {
    paddingHorizontal: 16,
    paddingTop: 20,
    paddingBottom: 130,
    flexGrow: 1,
  },
  emptyStateContainer: {
    marginTop: 60,
    alignItems: 'flex-start',
    paddingHorizontal: 6,
  },
  emptyGreeting: {
    lineHeight: 42,
    marginBottom: 8,
  },
  emptySubtitle: {
    lineHeight: 24,
  },
  userMessageRow: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    marginBottom: 12,
    width: '100%',
  },
  userBubble: {
    maxWidth: '82%',
    paddingHorizontal: 16,
    paddingVertical: 12,
    alignSelf: 'flex-end',
  },
  agentMessageRow: {
    flexDirection: 'row',
    justifyContent: 'flex-start',
    marginBottom: 12,
    width: '100%',
  },
  agentBubble: {
    maxWidth: '86%',
    paddingHorizontal: 16,
    paddingVertical: 12,
    alignSelf: 'flex-start',
  },
  messageText: {
    lineHeight: 22,
  },
  inlineCard: {
    marginTop: 12,
    padding: 14,
    width: '100%',
  },
  inlineCardTitle: {
    marginBottom: 4,
  },
  inlineCardDesc: {
    lineHeight: 18,
  },
  callButtonWrapper: {
    position: 'absolute',
    bottom: 76,
    left: 0,
    right: 0,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 10,
  },
  breathingRing: {
    position: 'absolute',
    width: 90,
    height: 90,
    borderRadius: 45,
    borderWidth: 1.5,
  },
  floatingCallButton: {
    width: 72,
    height: 72,
    borderRadius: 36,
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#D92D20',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 10,
    elevation: 6,
  },
  voiceStatusText: {
    position: 'absolute',
    bottom: -22,
    textAlign: 'center',
  },
  composerContainer: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderTopWidth: 1,
  },
  composerPill: {
    flexDirection: 'row',
    alignItems: 'center',
    borderRadius: 28,
    borderWidth: 1,
    paddingHorizontal: 14,
    minHeight: 52,
    maxHeight: 110,
  },
  composerInput: {
    flex: 1,
    paddingVertical: 8,
    maxHeight: 90,
  },
  micIconBtn: {
    padding: 8,
    marginRight: 4,
  },
  sendButton: {
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
