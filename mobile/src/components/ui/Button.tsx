import React from 'react';
import {
  Text,
  StyleSheet,
  Pressable,
  View,
  ActivityIndicator,
  ViewStyle,
  TextStyle,
} from 'react-native';
import Animated, {
  useSharedValue,
  useAnimatedStyle,
  withTiming,
  useReducedMotion,
} from 'react-native-reanimated';
import { ArrowUpRight } from 'lucide-react-native';
import { useTheme } from '../../theme';

export type ButtonVariant = 'primary' | 'secondary' | 'outline' | 'text' | 'destructive';

interface ButtonProps {
  label: string;
  onPress: () => void;
  variant?: ButtonVariant;
  disabled?: boolean;
  loading?: boolean;
  style?: ViewStyle;
  textStyle?: TextStyle;
  accessibilityLabel?: string;
  testID?: string;
}

export const Button: React.FC<ButtonProps> = ({
  label,
  onPress,
  variant = 'primary',
  disabled = false,
  loading = false,
  style,
  textStyle,
  accessibilityLabel,
  testID,
}) => {
  const { colors, typography, shapes, fontScale, isDark } = useTheme();
  const reducedMotion = useReducedMotion();

  const scale = useSharedValue(1);
  const arrowRotate = useSharedValue(0);
  const [isTextPressed, setIsTextPressed] = React.useState(false);

  const handlePressIn = () => {
    if (disabled || loading) return;
    if (variant === 'text') {
      setIsTextPressed(true);
      return;
    }
    if (!reducedMotion) {
      scale.value = withTiming(0.97, { duration: 120 });
      arrowRotate.value = withTiming(25, { duration: 150 });
    }
  };

  const handlePressOut = () => {
    if (variant === 'text') {
      setIsTextPressed(false);
      return;
    }
    if (!reducedMotion) {
      scale.value = withTiming(1, { duration: 120 });
      arrowRotate.value = withTiming(0, { duration: 150 });
    }
  };

  const animatedStyle = useAnimatedStyle(() => ({
    transform: [{ scale: scale.value }],
  }));

  const animatedArrowStyle = useAnimatedStyle(() => ({
    transform: [{ rotate: `${arrowRotate.value}deg` }],
  }));

  // Background and border styles
  let containerBg: string = 'transparent';
  let borderWidth: number = 0;
  let borderColor: string = 'transparent';
  let textColor: string = colors.text;

  switch (variant) {
    case 'primary':
      containerBg = colors.ink;
      textColor = colors.inkContrast;
      break;
    case 'secondary':
      containerBg = colors.fillSoft;
      textColor = colors.text;
      break;
    case 'outline':
      containerBg = 'transparent';
      borderWidth = shapes.borderWidth;
      borderColor = colors.border;
      textColor = colors.text;
      break;
    case 'destructive':
      containerBg = 'transparent';
      borderWidth = shapes.borderWidth;
      borderColor = colors.callRed;
      textColor = colors.callRed;
      break;
    case 'text':
      containerBg = 'transparent';
      textColor = colors.text;
      break;
  }

  if (variant === 'text') {
    return (
      <Pressable
        onPress={onPress}
        onPressIn={handlePressIn}
        onPressOut={handlePressOut}
        disabled={disabled || loading}
        accessibilityRole="button"
        accessibilityLabel={accessibilityLabel || label}
        testID={testID}
        style={[styles.textButtonContainer, style]}
      >
        <Text
          style={[
            styles.textButtonLabel,
            {
              color: textColor,
              fontSize: typography.sizes.body * fontScale,
              fontFamily: typography.fonts.sansMedium,
              textDecorationLine: isTextPressed ? 'underline' : 'none',
              opacity: disabled ? 0.45 : 1,
            },
            textStyle,
          ]}
        >
          {label}
        </Text>
      </Pressable>
    );
  }

  return (
    <Animated.View style={[{ width: '100%' }, style, animatedStyle]}>
      <Pressable
        onPress={onPress}
        onPressIn={handlePressIn}
        onPressOut={handlePressOut}
        disabled={disabled || loading}
        accessibilityRole="button"
        accessibilityLabel={accessibilityLabel || label}
        testID={testID}
        style={[
          styles.baseButton,
          {
            backgroundColor: containerBg,
            borderWidth,
            borderColor,
            opacity: disabled ? 0.45 : 1,
          },
        ]}
      >
        {loading ? (
          <ActivityIndicator color={textColor} size="small" />
        ) : (
          <View style={styles.contentRow}>
            <Text
              style={[
                styles.label,
                {
                  color: textColor,
                  fontSize: typography.sizes.body * fontScale,
                  fontFamily: typography.fonts.sansMedium,
                },
                textStyle,
              ]}
            >
              {label}
            </Text>

            {variant === 'primary' && (
              <Animated.View
                style={[
                  styles.primaryIconPill,
                  {
                    backgroundColor: isDark ? '#232326' : '#ECECE9',
                  },
                  animatedArrowStyle,
                ]}
              >
                <ArrowUpRight size={16} color={colors.ink} strokeWidth={2} />
              </Animated.View>
            )}
          </View>
        )}
      </Pressable>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  baseButton: {
    width: '100%',
    height: 56,
    minHeight: 48,
    borderRadius: 9999,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 20,
    flexDirection: 'row',
  },
  contentRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
  },
  label: {
    textAlign: 'center',
  },
  primaryIconPill: {
    width: 28,
    height: 28,
    borderRadius: 14,
    justifyContent: 'center',
    alignItems: 'center',
    marginLeft: 10,
  },
  textButtonContainer: {
    paddingVertical: 10,
    paddingHorizontal: 8,
    alignSelf: 'center',
  },
  textButtonLabel: {
    textAlign: 'center',
  },
});
