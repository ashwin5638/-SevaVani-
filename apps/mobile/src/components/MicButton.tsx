import { View, StyleSheet } from "react-native";
import { TouchableOpacity } from "react-native-gesture-handler";
import Animated, { useSharedValue, useAnimatedStyle, withSpring, withTiming } from "react-native-reanimated";

interface MicButtonProps {
  onPress: () => void;
  size?: number;
  recording?: boolean;
}

export const MicButton = ({ onPress, size = 80, recording = false }: MicButtonProps) => {
  const scale = useSharedValue(1);
  const rotation = useSharedValue(0);

  const pressIn = () => {
    scale.value = withSpring(0.9, { damping: 10, stiffness: 100 });
    if (recording) {
      rotation.value = withTiming(rotation.value + 0.1, { duration: 100 });
    }
  };

  const pressOut = () => {
    scale.value = withSpring(1, { damping: 10, stiffness: 100 });
  };

  const animatedStyle = useAnimatedStyle(() => ({
    transform: [
      { scale: scale.value },
      { rotate: `${rotation.value}rad` },
    ],
  }));

  return (
    <TouchableOpacity
      style={[styles.container, { width: size, height: size }, animatedStyle]}
      onPress={onPress}
      onPressIn={pressIn}
      onPressOut={pressOut}
      activeOpacity={0.9}
    >
      <View style={[styles.inner, { width: size * 0.6, height: size * 0.6 }]}>
        {recording ? (
          <View style={styles.square} />
        ) : (
          <View style={styles.dot} />
        )}
      </View>
      {recording && (
        <Animated.View
          style={[
            styles.pulse,
            {
              width: size,
              height: size,
              borderRadius: size / 2,
            },
          ]}
        />
      )}
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  container: {
    borderRadius: 999,
    backgroundColor: "#2E7D32",
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#2E7D32",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 6,
    overflow: "hidden",
  },
  inner: {
    borderRadius: 999,
    backgroundColor: "#fff",
    justifyContent: "center",
    alignItems: "center",
  },
  dot: {
    width: "60%",
    height: "60%",
    borderRadius: 999,
    backgroundColor: "#2E7D32",
  },
  square: {
    width: "45%",
    height: "45%",
    borderRadius: 4,
    backgroundColor: "#fff",
  },
  pulse: {
    position: "absolute",
    borderWidth: 2,
    borderColor: "#2E7D32",
    opacity: 0,
  },
});