import { View, Text, TouchableOpacity, StyleSheet, Switch, Alert } from "react-native";
import { useTranslation } from "react-i18next";
import { useAuth } from "@/features/auth/useAuth";
import i18n from "@/i18n";

const LANGUAGES = [
  { code: "en", name: "English" },
  { code: "hi", name: "हिन्दी" },
  { code: "te", name: "తెలుగు" },
  { code: "mr", name: "मराठी" },
  { code: "ta", name: "தமிழ்" },
];

export default function SettingsScreen() {
  const { t } = useTranslation();
  const { logout, worker } = useAuth();

  const handleLanguageChange = (code: string) => {
    i18n.changeLanguage(code);
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("settings.title")}</Text>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t("settings.language")}</Text>
        {LANGUAGES.map((lang) => (
          <TouchableOpacity
            key={lang.code}
            style={[
              styles.languageRow,
              i18n.language === lang.code && styles.languageRowActive,
            ]}
            onPress={() => handleLanguageChange(lang.code)}
          >
            <Text style={styles.languageName}>{lang.name}</Text>
            {i18n.language === lang.code && <Text style={styles.checkmark}>✓</Text>}
          </TouchableOpacity>
        ))}
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t("settings.notifications")}</Text>
        <View style={styles.toggleRow}>
          <Text style={styles.toggleLabel}>Push Notifications</Text>
          <Switch
            value={true}
            onValueChange={() => {}}
            trackColor={{ false: "#ddd", true: "#2E7D32" }}
            thumbColor="#fff"
          />
        </View>
        <View style={styles.toggleRow}>
          <Text style={styles.toggleLabel}>Vibration</Text>
          <Switch
            value={true}
            onValueChange={() => {}}
            trackColor={{ false: "#ddd", true: "#2E7D32" }}
            thumbColor="#fff"
          />
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t("settings.voiceSpeed")}</Text>
        <View style={styles.sliderContainer}>
          <Text style={styles.sliderLabel}>Slow</Text>
          <View style={styles.sliderTrack}>
            <View style={styles.sliderProgress} />
            <View style={styles.sliderThumb} />
          </View>
          <Text style={styles.sliderLabel}>Fast</Text>
        </View>
      </View>

      {worker && (
        <View style={styles.infoSection}>
          <Text style={styles.infoLabel}>Worker ID</Text>
          <Text style={styles.infoValue}>{worker.id}</Text>
          <Text style={styles.infoLabel}>Phone</Text>
          <Text style={styles.infoValue}>{worker.phone}</Text>
          <Text style={styles.infoLabel}>Role</Text>
          <Text style={styles.infoValue}>{worker.role}</Text>
        </View>
      )}

      <TouchableOpacity style={styles.logoutButton} onPress={logout}>
        <Text style={styles.logoutButtonText}>Logout</Text>
      </TouchableOpacity>

      <View style={styles.versionContainer}>
        <Text style={styles.versionText}>SevaVani v0.1.0</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  header: { padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  title: { fontSize: 20, fontWeight: "700", color: "#1B5E20" },
  section: { backgroundColor: "#fff", marginHorizontal: 16, marginTop: 16, borderRadius: 12, padding: 16 },
  sectionTitle: { fontSize: 16, fontWeight: "600", color: "#333", marginBottom: 12 },
  languageRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: "#eee" },
  languageRowActive: { backgroundColor: "#E8F5E9" },
  languageName: { fontSize: 16, color: "#333" },
  checkmark: { color: "#2E7D32", fontWeight: "bold", fontSize: 18 },
  toggleRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: "#eee" },
  toggleLabel: { fontSize: 16, color: "#333" },
  sliderContainer: { flexDirection: "row", alignItems: "center", gap: 12 },
  sliderLabel: { fontSize: 14, color: "#666", width: 40 },
  sliderTrack: { flex: 1, height: 4, backgroundColor: "#ddd", borderRadius: 2, position: "relative" },
  sliderProgress: { position: "absolute", left: 0, top: 0, bottom: 0, width: "50%", backgroundColor: "#2E7D32", borderRadius: 2 },
  sliderThumb: { position: "absolute", left: "50%", top: -6, width: 16, height: 16, borderRadius: 8, backgroundColor: "#2E7D32", marginLeft: -8 },
  infoSection: { backgroundColor: "#fff", marginHorizontal: 16, marginTop: 16, borderRadius: 12, padding: 16 },
  infoLabel: { fontSize: 12, color: "#999", textTransform: "uppercase", letterSpacing: 0.5, marginTop: 12 },
  infoValue: { fontSize: 16, color: "#333", fontWeight: "500", marginTop: 4 },
  logoutButton: { margin: 16, backgroundColor: "#FFEBEE", borderRadius: 12, padding: 16, alignItems: "center" },
  logoutButtonText: { color: "#C62828", fontSize: 16, fontWeight: "600" },
  versionContainer: { padding: 16, alignItems: "center" },
  versionText: { fontSize: 12, color: "#999" },
});