import { useState } from "react";
import { View, Text, TouchableOpacity, StyleSheet, FlatList, RefreshControl, Alert } from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function AlertsScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [refreshing, setRefreshing] = useState(false);
  const [filter, setFilter] = useState<"open" | "acknowledged" | "all">("open");

  const { data: alerts, isLoading } = useQuery({
    queryKey: ["alerts", filter],
    queryFn: async () => {
      const res = await api.get("/v1/alerts", { params: { status: filter === "all" ? undefined : filter } });
      return res.data;
    },
  });

  const acknowledgeMutation = useMutation({
    mutationFn: (alertId: string) => api.post(`/v1/alerts/${alertId}/ack`, {}),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
    onError: (error: any) => {
      Alert.alert(t("common.error"), error.response?.data?.error?.message || t("common.error"));
    },
  });

  const onRefresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["alerts"] });
    setRefreshing(false);
  };

  const getSeverityStyle = (severity: string) => {
    switch (severity) {
      case "URGENT": return styles.urgent;
      case "WARNING": return styles.warning;
      default: return styles.info;
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("alerts.alertTitle")}</Text>
      </View>

      <View style={styles.filterRow}>
        {["all", "open", "acknowledged"].map((f) => (
          <TouchableOpacity
            key={f}
            style={[styles.filterChip, filter === f && styles.filterChipActive]}
            onPress={() => setFilter(f as any)}
          >
            <Text style={[styles.filterChipText, filter === f && styles.filterChipTextActive]}>{t(`alerts.filter.${f}`) || f}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <FlatList
        data={alerts || []}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <TouchableOpacity style={[styles.alertCard, getSeverityStyle(item.severity)]}>
            <View style={styles.alertHeader}>
              <Text style={styles.alertSeverity}>{t(`alerts.${item.message_key}`) || item.message_key}</Text>
              <Text style={styles.alertTime}>{new Date(item.created_at).toLocaleString()}</Text>
            </View>
            <Text style={styles.alertBeneficiary}>{item.beneficiary_name || "Beneficiary"}</Text>
            {item.referral_advised && <Text style={styles.referralBadge}>{t("alerts.referralAdvised")}</Text>}
            {!item.acknowledged_at && (
              <TouchableOpacity style={styles.ackButton} onPress={() => acknowledgeMutation.mutate(item.id)}>
                <Text style={styles.ackButtonText}>{t("alerts.acknowledge")}</Text>
              </TouchableOpacity>
            )}
            {item.acknowledged_at && <Text style={styles.acknowledgedText}>{t("alerts.acknowledged")}</Text>}
          </TouchableOpacity>
        )}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Text style={styles.emptyText}>{filter === "open" ? "No open alerts" : "No alerts"}</Text>
          </View>
        }
        contentContainerStyle={styles.listContent}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  header: { padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  title: { fontSize: 20, fontWeight: "700", color: "#1B5E20" },
  filterRow: { flexDirection: "row", gap: 8, padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  filterChip: { paddingHorizontal: 16, paddingVertical: 8, borderRadius: 20, borderWidth: 1, borderColor: "#ddd" },
  filterChipActive: { backgroundColor: "#2E7D32", borderColor: "#2E7D32" },
  filterChipText: { fontSize: 13, color: "#666" },
  filterChipTextActive: { color: "#fff" },
  listContent: { padding: 16 },
  alertCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderLeftWidth: 4,
  },
  urgent: { borderLeftColor: "#C62828" },
  warning: { borderLeftColor: "#F57F17" },
  info: { borderLeftColor: "#2E7D32" },
  alertHeader: { flexDirection: "row", justifyContent: "space-between", marginBottom: 8 },
  alertSeverity: { fontSize: 16, fontWeight: "600", color: "#333" },
  alertTime: { fontSize: 12, color: "#999" },
  alertBeneficiary: { fontSize: 14, color: "#666", marginBottom: 8 },
  referralBadge: { alignSelf: "flex-start", backgroundColor: "#FFEBEE", color: "#C62828", paddingHorizontal: 10, paddingVertical: 4, borderRadius: 12, fontSize: 11, fontWeight: "600", marginBottom: 8 },
  ackButton: { alignSelf: "flex-start", backgroundColor: "#2E7D32", paddingHorizontal: 16, paddingVertical: 8, borderRadius: 8 },
  ackButtonText: { color: "#fff", fontSize: 13, fontWeight: "600" },
  acknowledgedText: { alignSelf: "flex-start", color: "#2E7D32", fontSize: 13, fontWeight: "500" },
  emptyContainer: { flex: 1, justifyContent: "center", alignItems: "center", padding: 32 },
  emptyText: { fontSize: 16, color: "#999" },
});