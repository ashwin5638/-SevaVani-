import { View, Text, TouchableOpacity, StyleSheet, FlatList, ScrollView } from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";
import { useLocalSearchParams } from "expo-router";
import { BPChart } from "@/components/BPChart";

export default function BeneficiaryScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { id } = useLocalSearchParams<{ id: string }>();

  const { data: beneficiary, isLoading } = useQuery({
    queryKey: ["beneficiary", id],
    queryFn: async () => {
      const res = await api.get(`/v1/beneficiaries/${id}`);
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

  if (!beneficiary) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Beneficiary not found</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <Text style={styles.title}>{beneficiary.name}</Text>
        <Text style={styles.typeBadge}>{t(`beneficiary.${beneficiary.type.toLowerCase()}`)}</Text>
      </View>

      <View style={styles.infoCard}>
        {beneficiary.dob && (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>{t("beneficiary.dob")}</Text>
            <Text style={styles.infoValue}>{beneficiary.dob}</Text>
          </View>
        )}
        {beneficiary.lmp_date && (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>{t("beneficiary.lmp")}</Text>
            <Text style={styles.infoValue}>{beneficiary.lmp_date}</Text>
          </View>
        )}
        {beneficiary.edd && (
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>{t("beneficiary.edd")}</Text>
            <Text style={styles.infoValue}>{beneficiary.edd}</Text>
          </View>
        )}
        {beneficiary.is_high_risk && (
          <View style={styles.highRiskRow}>
            <Text style={styles.highRiskText}>{t("beneficiary.highRisk")}</Text>
          </View>
        )}
      </View>

      {beneficiary.visits?.length > 0 && (
        <>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>{t("beneficiary.ancVisits")}</Text>
          </View>
          {beneficiary.visits.map((visit: any) => (
            <View key={visit.id} style={styles.visitCard}>
              <View style={styles.visitHeader}>
                <Text style={styles.visitDate}>{new Date(visit.visit_date).toLocaleDateString()}</Text>
                {visit.gestation_weeks && <Text style={styles.gestation}>{visit.gestation_weeks} weeks</Text>}
              </View>
              {visit.bp_systolic && visit.bp_diastolic && (
                <Text style={styles.bpText}>BP: {visit.bp_systolic}/{visit.bp_diastolic}</Text>
              )}
              {visit.hemoglobin && <Text style={styles.hbText}>Hb: {visit.hemoglobin} g/dL</Text>}
              {visit.weight_kg && <Text style={styles.weightText}>Weight: {visit.weight_kg} kg</Text>}
              {(visit.symptoms?.length ?? 0) > 0 && <Text style={styles.symptomsText}>Symptoms: {visit.symptoms.join(", ")}</Text>}
              {(visit.vaccines_given?.length ?? 0) > 0 && <Text style={styles.vaccinesText}>Vaccines: {visit.vaccines_given.join(", ")}</Text>}
            </View>
          ))}
        </>
      )}

      {beneficiary.visits?.length > 0 && beneficiary.visits.some((v: any) => v.bp_systolic && v.bp_diastolic) && (
        <>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>{t("beneficiary.bpTrend")}</Text>
          </View>
          <BPChart data={beneficiary.visits.filter((v: any) => v.bp_systolic && v.bp_diastolic).map((v: any) => ({
            date: v.visit_date,
            systolic: v.bp_systolic,
            diastolic: v.bp_diastolic,
          }))} />
        </>
      )}

      {beneficiary.vaccinations?.length > 0 && (
        <>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>{t("beneficiary.vaccinations")}</Text>
          </View>
          <FlatList
            data={beneficiary.vaccinations}
            keyExtractor={(item) => item.id}
            renderItem={({ item }) => (
              <View style={styles.vaccineRow}>
                <View style={styles.vaccineInfo}>
                  <Text style={styles.vaccineName}>{item.vaccine}</Text>
                  <Text style={styles.vaccineDate}>Due: {item.due_date}</Text>
                </View>
                <View style={[styles.vaccineStatus, { backgroundColor: getStatusColor(item.status) }]}>
                  <Text style={styles.vaccineStatusText}>{item.status}</Text>
                </View>
              </View>
            )}
          />
        </>
      )}
    </ScrollView>
  );
}

function getStatusColor(status: string) {
  switch (status) {
    case "GIVEN": return "#E8F5E9";
    case "DUE": return "#FFF3E0";
    case "MISSED": return "#FFEBEE";
    default: return "#F5F5F5";
  }
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  loadingContainer: { flex: 1, justifyContent: "center", alignItems: "center" },
  loadingText: { fontSize: 16, color: "#666" },
  content: { paddingBottom: 32 },
  header: { padding: 20, backgroundColor: "#fff", alignItems: "center", borderBottomWidth: 1, borderBottomColor: "#eee" },
  title: { fontSize: 24, fontWeight: "700", color: "#1B5E20" },
  typeBadge: { marginTop: 4, paddingHorizontal: 12, paddingVertical: 4, backgroundColor: "#E8F5E9", borderRadius: 12 },
  infoCard: { backgroundColor: "#fff", borderRadius: 12, padding: 16, margin: 16 },
  infoRow: { flexDirection: "row", justifyContent: "space-between", paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#eee" },
  infoLabel: { fontSize: 14, color: "#666" },
  infoValue: { fontSize: 14, color: "#333", fontWeight: "500" },
  highRiskRow: { marginTop: 8, padding: 12, backgroundColor: "#FFEBEE", borderRadius: 8 },
  highRiskText: { color: "#C62828", fontWeight: "600", fontSize: 14 },
  sectionHeader: { paddingHorizontal: 16, marginTop: 8 },
  sectionTitle: { fontSize: 18, fontWeight: "700", color: "#333" },
  visitCard: { backgroundColor: "#fff", borderRadius: 12, padding: 16, marginHorizontal: 16, marginBottom: 12 },
  visitHeader: { flexDirection: "row", justifyContent: "space-between", marginBottom: 8 },
  visitDate: { fontSize: 14, fontWeight: "600", color: "#333" },
  gestation: { fontSize: 14, color: "#2E7D32", fontWeight: "500" },
  bpText: { fontSize: 14, color: "#333", marginBottom: 4 },
  hbText: { fontSize: 14, color: "#333", marginBottom: 4 },
  weightText: { fontSize: 14, color: "#333", marginBottom: 4 },
  symptomsText: { fontSize: 13, color: "#C62828", marginBottom: 4 },
  vaccinesText: { fontSize: 13, color: "#2E7D32", marginBottom: 4 },
  vaccineRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", backgroundColor: "#fff", borderRadius: 12, padding: 16, marginHorizontal: 16, marginBottom: 12 },
  vaccineInfo: { flex: 1 },
  vaccineName: { fontSize: 16, fontWeight: "600", color: "#333" },
  vaccineDate: { fontSize: 13, color: "#666", marginTop: 2 },
  vaccineStatus: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 20 },
  vaccineStatusText: { fontSize: 11, fontWeight: "600" },
});