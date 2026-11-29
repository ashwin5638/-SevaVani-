import { View, Text, TouchableOpacity, StyleSheet, FlatList } from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";
import { useLocalSearchParams } from "expo-router";

export default function HouseholdDetailScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { id } = useLocalSearchParams<{ id: string }>();

  const { data: household, isLoading } = useQuery({
    queryKey: ["household", id],
    queryFn: async () => {
      const res = await api.get(`/v1/households/${id}`);
      return res.data;
    },
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Loading...</Text>
      </View>
    );
  }

  if (!household) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Household not found</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("households.title")}</Text>
      </View>

      <View style={styles.detailCard}>
        <Text style={styles.detailLabel}>{t("households.ward")}</Text>
        <Text style={styles.detailValue}>{t("households.ward", { ward: household.ward || "N/A" })}</Text>
        <View style={styles.divider} />
        <Text style={styles.detailLabel}>{t("households.headOfHousehold")}</Text>
        <Text style={styles.detailValue}>{household.head_of_household || "N/A"}</Text>
        <View style={styles.divider} />
        <Text style={styles.detailLabel}>{t("households.address")}</Text>
        <Text style={styles.detailValue}>{household.address_note || "N/A"}</Text>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t("households.beneficiaries")}</Text>
        <FlatList
          data={household.beneficiaries || []}
          keyExtractor={(item) => item.id}
          renderItem={({ item }) => (
            <TouchableOpacity style={styles.beneficiaryCard} onPress={() => router.push(`/beneficiary/${item.id}`)}>
              <View style={styles.beneficiaryInfo}>
                <Text style={styles.beneficiaryName}>{item.name}</Text>
                <Text style={styles.beneficiaryType}>{item.type}</Text>
              </View>
              <View style={styles.beneficiaryMeta}>
                {item.is_high_risk && <Text style={styles.highRiskBadge}>{t("beneficiary.highRisk")}</Text>}
                {item.dob && <Text style={styles.beneficiaryDob}>{item.dob}</Text>}
              </View>
            </TouchableOpacity>
          )}
          ListEmptyComponent={
            <View style={styles.emptyContainer}>
              <Text style={styles.emptyText}>No beneficiaries</Text>
            </View>
          }
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  loadingContainer: { flex: 1, justifyContent: "center", alignItems: "center" },
  loadingText: { fontSize: 16, color: "#666" },
  header: { padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  title: { fontSize: 20, fontWeight: "700", color: "#1B5E20" },
  detailCard: { backgroundColor: "#fff", borderRadius: 12, padding: 16, margin: 16 },
  detailLabel: { fontSize: 13, color: "#999", textTransform: "uppercase", letterSpacing: 0.5 },
  detailValue: { fontSize: 16, color: "#333", fontWeight: "500", marginTop: 4, marginBottom: 12 },
  divider: { height: 1, backgroundColor: "#eee" },
  section: { marginHorizontal: 16 },
  sectionTitle: { fontSize: 16, fontWeight: "600", color: "#333", marginBottom: 12 },
  beneficiaryCard: {
    flexDirection: "row",
    justifyContent: "space-between",
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  beneficiaryInfo: { flex: 1 },
  beneficiaryName: { fontSize: 16, fontWeight: "600", color: "#333" },
  beneficiaryType: { fontSize: 13, color: "#666", marginTop: 2, textTransform: "capitalize" },
  beneficiaryMeta: { alignItems: "flex-end" },
  highRiskBadge: { backgroundColor: "#FFEBEE", color: "#C62828", paddingHorizontal: 8, paddingVertical: 2, borderRadius: 10, fontSize: 11, fontWeight: "600" },
  beneficiaryDob: { fontSize: 12, color: "#999", marginTop: 4 },
  emptyContainer: { padding: 32, alignItems: "center" },
  emptyText: { fontSize: 16, color: "#999" },
});