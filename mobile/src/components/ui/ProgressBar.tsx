import React, { useEffect } from 'react';
import { View, StyleSheet } from 'react-native';
import Animated, {
  useSharedValue,
  useAnimatedStyle,
  withTiming,
  useReducedMotion,
} from 'react-native-reanimated';
import { useTheme } from '../../theme';

interface ProgressBarProps {
  currentStep: number;
  totalSteps: number;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  currentStep,
  totalSteps,
}) => {
  const { colors } = useTheme();
  const reducedMotion = useReducedMotion();
  const progress = useSharedValue(currentStep / totalSteps);

  useEffect(() => {
    const target = currentStep / totalSteps;
    if (reducedMotion) {
      progress.value = target;
    } else {
      progress.value = withTiming(target, { duration: 300 });
    }
  }, [currentStep, totalSteps]);

  const animatedStyle = useAnimatedStyle(() => ({
    width: `${Math.min(Math.max(progress.value * 100, 0), 100)}%`,
  }));

  return (
    <View style={[styles.track, { backgroundColor: colors.fillSoft }]}>
      <Animated.View
        style={[
          styles.fill,
          { backgroundColor: colors.ink },
          animatedStyle,
        ]}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  track: {
    height: 3,
    width: '100%',
    borderRadius: 2,
    overflow: 'hidden',
  },
  fill: {
    height: '100%',
    borderRadius: 2,
  },
});
