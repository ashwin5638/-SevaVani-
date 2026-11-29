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
  },
  web: {
    favicon: "./assets/icons/favicon.png",
  },
  plugins: [
    "expo-router",
    "expo-dev-client",
    "expo-localization",
    [
      "expo-splash-screen",
      {
        image: "./assets/images/splash.png",
        backgroundColor: "#2E7D32",
        resizeMode: "contain",
      },
    ],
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
      "expo-audio",
      {
        microphonePermission: "Allow SevaVani to record voice notes for patient visits",
        recordAudioAndroid: true,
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