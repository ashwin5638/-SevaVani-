import { View, Text, StyleSheet, Animated } from "react-native";
import { useNetInfo } from "@react-native-community/netinfo";
import { useTranslation } from "react-i18next";

export const NetworkBanner = () => {
  const { t } = useTranslation();
  const netInfo = useNetInfo();
  const isOnline = netInfo.isConnected ?? true;

  const translateY = new Animated.Value(isOnline ? -50 : 0);

  return (
    <Animated.View
      style={[
        styles.banner,
        { transform: [{ translateY }] },
        isOnline ? styles.bannerHidden : styles.bannerVisible,
      ]}
    >
      <View style={styles.bannerContent}>
        <Text style={styles.bannerText}>
          {isOnline ? t("network.online") : t("network.offline")}
        </Text>
      </View>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  banner: {
    position: "absolute",
    top: 0,
    left: 0,
    right: 0,
    paddingVertical: 8,
    alignItems: "center",
  },
  bannerHidden: { backgroundColor: "#2E7D32" },
  bannerVisible: { backgroundColor: "#C62828" },
  bannerContent: { paddingHorizontal: 16 },
  bannerText: { color: "#fff", fontSize: 13, fontWeight: "600" },
});