import * as Haptics from "expo-haptics";

export const useHaptics = () => {
  const impactAsync = async (style: "light" | "medium" | "heavy" = "medium") => {
    try {
      switch (style) {
        case "light":
          await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
          break;
        case "medium":
          await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
          break;
        case "heavy":
          await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
          break;
      }
    } catch {
      // Haptics not available on all platforms
    }
  };

  const notificationAsync = async (type: "success" | "warning" | "error" = "success") => {
    try {
      switch (type) {
        case "success":
          await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
          break;
        case "warning":
          await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning);
          break;
        case "error":
          await Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
          break;
      }
    } catch {
      // Haptics not available
    }
  };

  const selectionAsync = async () => {
    try {
      await Haptics.selectionAsync();
    } catch {
      // Haptics not available
    }
  };

  return {
    impactAsync,
    notificationAsync,
    selectionAsync,
  };
};