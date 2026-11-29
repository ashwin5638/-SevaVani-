import { useState } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Alert,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
} from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { useAuth, type RegisterPayload } from "@/hooks/useAuth";
import { getApiErrorMessage } from "@/api/errors";

const ROLES: RegisterPayload["role"][] = ["ASHA", "ANGANWADI", "ANM", "SUPERVISOR"];
const LANGUAGES: RegisterPayload["language"][] = ["en", "hi", "te", "mr", "ta"];

export default function SignupScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { register } = useAuth();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [role, setRole] = useState<RegisterPayload["role"]>("ASHA");
  const [language, setLanguage] = useState<RegisterPayload["language"]>("en");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSignup = async () => {
    if (!name.trim() || !email.trim() || !password) {
      Alert.alert(t("common.error"), t("auth.fillRequired"));
      return;
    }
    if (password.length < 8) {
      Alert.alert(t("common.error"), t("auth.passwordTooShort"));
      return;
    }
    if (password !== confirmPassword) {
      Alert.alert(t("common.error"), t("auth.passwordsDontMatch"));
      return;
    }

    setLoading(true);
    try {
      await register({
        name: name.trim(),
        email: email.trim(),
        password,
        phone: phone.trim() || undefined,
        role,
        language,
      });
      router.replace("/login");
    } catch (error) {
      Alert.alert(t("common.error"), getApiErrorMessage(error, t("auth.registerFailed")));
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "ios" ? "padding" : "height"}
    >
      <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
        <Text style={styles.title}>{t("auth.createAccount")}</Text>
        <Text style={styles.subtitle}>{t("auth.signupSubtitle")}</Text>

        <Text style={styles.label}>{t("auth.name")} *</Text>
        <TextInput
          style={styles.input}
          value={name}
          onChangeText={setName}
          placeholder="Asha Devi"
          editable={!loading}
        />

        <Text style={styles.label}>{t("auth.email")} *</Text>
        <TextInput
          style={styles.input}
          value={email}
          onChangeText={setEmail}
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="email"
          textContentType="username"
          placeholder="you@example.com"
          editable={!loading}
        />

        <Text style={styles.label}>{t("auth.phoneOptional")}</Text>
        <TextInput
          style={styles.input}
          value={phone}
          onChangeText={setPhone}
          keyboardType="phone-pad"
          placeholder="+919876543210"
          editable={!loading}
        />

        <Text style={styles.label}>{t("auth.password")} *</Text>
        <View style={styles.passwordRow}>
          <TextInput
            style={[styles.input, styles.passwordInput]}
            value={password}
            onChangeText={setPassword}
            secureTextEntry={!showPassword}
            autoCapitalize="none"
            autoCorrect={false}
            autoComplete="new-password"
            textContentType="newPassword"
            placeholder="••••••••"
            editable={!loading}
          />
          <TouchableOpacity style={styles.showButton} onPress={() => setShowPassword((v) => !v)}>
            <Text style={styles.showButtonText}>{showPassword ? t("auth.hide") : t("auth.show")}</Text>
          </TouchableOpacity>
        </View>

        <Text style={styles.label}>{t("auth.confirmPassword")} *</Text>
        <TextInput
          style={styles.input}
          value={confirmPassword}
          onChangeText={setConfirmPassword}
          secureTextEntry={!showPassword}
          autoCapitalize="none"
          autoCorrect={false}
          autoComplete="new-password"
          textContentType="newPassword"
          placeholder="••••••••"
          editable={!loading}
        />

        <Text style={styles.label}>{t("auth.role")}</Text>
        <View style={styles.chipRow}>
          {ROLES.map((item) => (
            <TouchableOpacity
              key={item}
              style={[styles.chip, role === item && styles.chipActive]}
              onPress={() => setRole(item)}
            >
              <Text style={[styles.chipText, role === item && styles.chipTextActive]}>{item}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <Text style={styles.label}>{t("auth.language")}</Text>
        <View style={styles.chipRow}>
          {LANGUAGES.map((item) => (
            <TouchableOpacity
              key={item}
              style={[styles.chip, language === item && styles.chipActive]}
              onPress={() => setLanguage(item)}
            >
              <Text style={[styles.chipText, language === item && styles.chipTextActive]}>{item.toUpperCase()}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <TouchableOpacity
          style={[styles.button, loading && styles.buttonDisabled]}
          onPress={handleSignup}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.buttonText}>{t("auth.signUp")}</Text>
          )}
        </TouchableOpacity>

        <TouchableOpacity style={styles.loginLink} onPress={() => router.back()} disabled={loading}>
          <Text style={styles.loginLinkText}>{t("auth.haveAccount")}</Text>
        </TouchableOpacity>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  scrollContent: { padding: 24, paddingBottom: 40 },
  title: { fontSize: 26, fontWeight: "700", color: "#1B5E20", marginTop: 16 },
  subtitle: { fontSize: 15, color: "#666", marginTop: 4, marginBottom: 24 },
  label: { fontSize: 14, fontWeight: "500", color: "#333", marginBottom: 8, marginTop: 8 },
  input: {
    borderWidth: 1,
    borderColor: "#ddd",
    borderRadius: 12,
    padding: 14,
    fontSize: 16,
    backgroundColor: "#fff",
  },
  passwordRow: { position: "relative" },
  passwordInput: { paddingRight: 70 },
  showButton: { position: "absolute", right: 12, top: 14 },
  showButtonText: { color: "#2E7D32", fontWeight: "600", fontSize: 14 },
  chipRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 20,
    backgroundColor: "#fff",
    borderWidth: 1,
    borderColor: "#ddd",
  },
  chipActive: { backgroundColor: "#2E7D32", borderColor: "#2E7D32" },
  chipText: { fontSize: 13, color: "#555" },
  chipTextActive: { color: "#fff", fontWeight: "600" },
  button: {
    backgroundColor: "#2E7D32",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
    marginTop: 28,
  },
  buttonDisabled: { opacity: 0.7 },
  buttonText: { color: "#fff", fontSize: 16, fontWeight: "600" },
  loginLink: { alignItems: "center", padding: 16 },
  loginLinkText: { color: "#2E7D32", fontSize: 15, fontWeight: "600" },
});
