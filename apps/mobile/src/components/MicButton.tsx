import { useState } from 'react';
import { View, StyleSheet } from 'react-native';
import { TouchableOpacity } from 'react-native-gesture-handler';
import { Ionicons } from '@expo/vector-icons';
import Animated, { useSharedValue, useAnimatedStyle, withTiming } from 'react-native-reanimated';
import { colors } from '@/theme';

const AnimatedTouchableOpacity = Animated.createAnimatedComponent(TouchableOpacity);

interface MicButtonProps {
  onPress: () => void;
  size?: number;
  recording?: boolean;
  accessibilityLabel?: string;
}

export const MicButton = ({
  onPress,
  size = 80,
  recording = false,
  accessibilityLabel,
}: MicButtonProps) => {
  const scale = useSharedValue(1);
  const [focused, setFocused] = useState(false);

  const pressIn = () => {
    scale.value = withTiming(0.96, { duration: 90 });
  };

  const pressOut = () => {
    scale.value = withTiming(1, { duration: 110 });
  };

  const animatedStyle = useAnimatedStyle(() => ({
    transform: [{ scale: scale.value }],
  }));

  return (
    <AnimatedTouchableOpacity
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      focusable
      hitSlop={12}
      style={[
        styles.container,
        focused && styles.focused,
        { width: size, height: size },
        animatedStyle,
      ]}
      onPress={onPress}
      onPressIn={pressIn}
      onPressOut={pressOut}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      activeOpacity={1}
    >
      <View
        style={[
          styles.cap,
          {
            width: size * 0.72,
            height: size * 0.72,
            backgroundColor: recording ? colors.primary[800] : colors.primary[600],
          },
        ]}
      >
        <Ionicons
          name={recording ? 'stop' : 'mic'}
          size={size * 0.32}
          color={colors.text.inverse}
        />
      </View>
    </AnimatedTouchableOpacity>
  );
};

const styles = StyleSheet.create({
  container: {
    borderRadius: 999,
    backgroundColor: colors.primary[100],
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 3,
    borderColor: colors.primary[200],
    shadowColor: colors.primary[900],
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.16,
    shadowRadius: 6,
    elevation: 4,
  },
  focused: { borderColor: colors.primary[900] },
  cap: {
    borderRadius: 999,
    justifyContent: 'center',
    alignItems: 'center',
    shadowColor: colors.primary[900],
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.2,
    shadowRadius: 3,
    elevation: 2,
  },
});
