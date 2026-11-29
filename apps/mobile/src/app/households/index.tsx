import { useState } from "react";
import { View, Text, TouchableOpacity, StyleSheet, FlatList, RefreshControl } from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function HouseholdsScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [refreshing, setRefreshing] = useState(false);
  const [selectedWard, setSelectedWard] = useState<string>("");

  const { data: households, isLoading } = useQuery({
    queryKey: ["households", selectedWard],
    queryFn: async () => {
      const res = await api.get("/v1/households", { params: { ward: selectedWard || undefined } });
      return res.data;
    },
  });

  const wards = [...new Set(households?.map((h: any) => h.ward).filter(Boolean))] as string[];

  const onRefresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["households"] });
    setRefreshing(false);
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("households.title")}</Text>
      </View>

      {wards.length > 0 && (
        <View style={styles.wardFilter}>
          <Text style={styles.wardLabel}>{t("households.ward")}</Text>
          <View style={styles.wardChips}>
            <TouchableOpacity
              style={[styles.wardChip, !selectedWard && styles.wardChipActive]}
              onPress={() => setSelectedWard("")}
            >
              <Text style={[styles.wardChipText, !selectedWard && styles.wardChipTextActive]}>All</Text>
            </TouchableOpacity>
            {wards.map((ward) => (
              <TouchableOpacity
                key={ward}
                style={[styles.wardChip, selectedWard === ward && styles.wardChipActive]}
                onPress={() => setSelectedWard(ward)}
              >
                <Text style={[styles.wardChipText, selectedWard === ward && styles.wardChipTextActive]}>{t("households.ward", { ward })}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      )}

      <FlatList
        data={households || []}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <TouchableOpacity style={styles.householdCard} onPress={() => router.push(`/households/${item.id}`)}>
            <View style={styles.householdInfo}>
              <Text style={styles.householdWard}>{t("households.ward", { ward: item.ward || "N/A" })}</Text>
              <Text style={styles.householdHead}>{t("households.headOfHousehold", { name: item.head_of_household || "N/A" })}</Text>
            </View>
            <Text style={styles.householdCount}>{t("households.beneficiaries", { count: item.beneficiaries_count })}</Text>
          </TouchableOpacity>
        )}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Text style={styles.emptyText}>{t("common.noData")}</Text>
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
  wardFilter: { padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  wardLabel: { fontSize: 14, fontWeight: "500", color: "#666", marginBottom: 8 },
  wardChips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  wardChip: { paddingHorizontal: 16, paddingVertical: 8, borderRadius: 20, borderWidth: 1, borderColor: "#ddd" },
  wardChipActive: { backgroundColor: "#2E7D32", borderColor: "#2E7D32" },
  wardChipText: { fontSize: 13, color: "#666" },
  wardChipTextActive: { color: "#fff" },
  listContent: { padding: 16 },
  householdCard: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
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
  householdInfo: { flex: 1 },
  householdWard: { fontSize: 16, fontWeight: "600", color: "#333" },
  householdHead: { fontSize: 14, color: "#666", marginTop: 2 },
  householdCount: { fontSize: 14, color: "#2E7D32", fontWeight: "500" },
  emptyContainer: { flex: 1, justifyContent: "center", alignItems: "center", padding: 32 },
  emptyText: { fontSize: 16, color: "#999" },
});