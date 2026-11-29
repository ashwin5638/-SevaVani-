import { ExpoConfig, ConfigContext } from "expo/config";

export default ({ config }: ConfigContext): ExpoConfig => ({
  ...config,
  name: "SevaVani",
  slug: "sevavani",
  scheme: "sevavani",
  version: "0.1.0",
  orientation: "portrait",
  icon: "./assets/icons/icon.png",
  userInterfaceStyle: "light",
  splash: {
    image: "./assets/images/splash.png",
    resizeMode: "contain",
    backgroundColor: "#2E7D32",
  },
  updates: {
    fallbackToCacheTimeout: 0,
  },
  assetBundlePatterns: ["**/*"],
  ios: {
    supportsTablet: false,
    bundleIdentifier: "org.sevavani.app",
  },
  android: {
    package: "org.sevavani.app",
    versionCode: 1,
    adaptiveIcon: {
      foregroundImage: "./assets/icons/adaptive-icon.png",
      backgroundColor: "#2E7D32",
    },
    permissions: ["RECORD_AUDIO", "POST_NOTIFICATIONS", "VIBRATE"],
    usesCleartextTraffic: true,
  },
  web: {
    favicon: "./assets/icons/favicon.png",
  },
  plugins: [
    "expo-router",
    "expo-dev-client",
    "expo-localization",
    [
      "expo-build-properties",
      {
        android: {
          usesCleartextTraffic: true,
        },
      },
    ],
    [
      "expo-notifications",
      {
        icon: "./assets/icons/notification-icon.png",
        color: "#2E7D32",
        sounds: ["./assets/sounds/alert.wav"],
      },
    ],
    [
      "expo-av",
      {
        microphonePermission: "Allow SevaVani to record voice notes for patient visits",
      },
    ],
  ],
  experiments: {
    typedRoutes: true,
  },
  extra: {
    apiUrl: process.env.EXPO_PUBLIC_API_URL || "http://10.0.2.2:8000",
  },
});