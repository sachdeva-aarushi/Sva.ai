import React from 'react';
import { Pressable, Text, StyleSheet, ViewStyle } from 'react-native';
import { useTheme } from '../../theme';

interface ChipProps {
  label: string;
  selected?: boolean;
  onPress?: () => void;
  style?: ViewStyle;
}

export const Chip: React.FC<ChipProps> = ({
  label,
  selected = false,
  onPress,
  style,
}) => {
  const { colors, typography, shapes, fontScale } = useTheme();

  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="checkbox"
      accessibilityState={{ checked: selected }}
      style={[
        styles.chip,
        {
          borderRadius: shapes.radii.full,
          borderWidth: shapes.borderWidth,
          borderColor: selected ? colors.ink : colors.border,
          backgroundColor: selected ? colors.ink : colors.fillSoft,
        },
        style,
      ]}
    >
      <Text
        style={[
          styles.chipText,
          {
            color: selected ? colors.inkContrast : colors.text,
            fontSize: typography.sizes.sm * fontScale,
            fontFamily: typography.fonts.sansMedium,
          },
        ]}
      >
        {label}
      </Text>
    </Pressable>
  );
};

const styles = StyleSheet.create({
  chip: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    minHeight: 40,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 8,
    marginBottom: 8,
  },
  chipText: {
    textTransform: 'capitalize',
  },
});
