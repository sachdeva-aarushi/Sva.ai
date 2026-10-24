import React, { useState } from 'react';
import {
  View,
  TextInput,
  Text,
  StyleSheet,
  TextInputProps,
  ViewStyle,
} from 'react-native';
import { useTheme } from '../../theme';

interface InputProps extends TextInputProps {
  label?: string;
  helperText?: string;
  error?: string;
  containerStyle?: ViewStyle;
}

export const Input: React.FC<InputProps> = ({
  label,
  helperText,
  error,
  containerStyle,
  style,
  ...rest
}) => {
  const { colors, typography, shapes, fontScale } = useTheme();
  const [isFocused, setIsFocused] = useState(false);

  return (
    <View style={[styles.container, containerStyle]}>
      {label && (
        <Text
          style={[
            styles.label,
            {
              color: colors.text,
              fontSize: typography.sizes.sm * fontScale,
              fontFamily: typography.fonts.sansMedium,
            },
          ]}
        >
          {label}
        </Text>
      )}

      <View
        style={[
          styles.inputWrapper,
          {
            backgroundColor: colors.surfaceSoft,
            borderRadius: shapes.radii.input,
            borderWidth: shapes.borderWidth,
            borderColor: error ? colors.callRed : isFocused ? colors.text : colors.border,
          },
        ]}
      >
        <TextInput
          placeholderTextColor={colors.muted}
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          style={[
            styles.input,
            {
              color: colors.text,
              fontSize: typography.sizes.body * fontScale,
              fontFamily: typography.fonts.sans,
            },
            style,
          ]}
          {...rest}
        />
      </View>

      {error ? (
        <Text
          style={[
            styles.errorText,
            {
              color: colors.callRed,
              fontSize: typography.sizes.xs * fontScale,
              fontFamily: typography.fonts.sans,
            },
          ]}
        >
          {error}
        </Text>
      ) : helperText ? (
        <Text
          style={[
            styles.helperText,
            {
              color: colors.muted,
              fontSize: typography.sizes.xs * fontScale,
              fontFamily: typography.fonts.sans,
            },
          ]}
        >
          {helperText}
        </Text>
      ) : null}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    width: '100%',
    marginBottom: 16,
  },
  label: {
    marginBottom: 8,
  },
  inputWrapper: {
    height: 56,
    justifyContent: 'center',
    paddingHorizontal: 16,
  },
  input: {
    flex: 1,
    height: '100%',
  },
  errorText: {
    marginTop: 6,
    marginLeft: 4,
  },
  helperText: {
    marginTop: 6,
    marginLeft: 4,
  },
});
