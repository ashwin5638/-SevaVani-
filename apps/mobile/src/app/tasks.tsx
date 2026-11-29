import { View, Text, TouchableOpacity, StyleSheet, FlatList, RefreshControl } from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function TasksScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [refreshing, setRefreshing] = useState(false);

  const { data: tasks, isLoading } = useQuery({
    queryKey: ["tasks", "today"],
    queryFn: async () => {
      const res = await api.get("/v1/tasks/today");
      return res.data;
    },
  });

  const onRefresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["tasks"] });
    setRefreshing(false);
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("tasks.title")}</Text>
      </View>

      <FlatList
        data={[
          ...(tasks?.visits?.map((v: any) => ({ ...v, type: "visit" })) || []),
          ...(tasks?.vaccinations?.map((v: any) => ({ ...v, type: "vaccine" })) || []),
        ]}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <TouchableOpacity style={styles.taskCard} onPress={() => router.push(`/beneficiary/${item.beneficiary_id}`)}>
            <View style={styles.taskIcon}>
              <Text style={styles.taskIconText}>{item.type === "visit" ? "🏠" : "💉"}</Text>
            </View>
            <View style={styles.taskInfo}>
              <Text style={styles.taskName}>{item.beneficiary_name}</Text>
              <Text style={styles.taskDetail}>
                {item.type === "visit"
                  ? item.days_until === 0
                    ? t("tasks.dueToday")
                    : t("tasks.dueTomorrow")
                  : item.days_overdue > 0
                  ? t("tasks.overdue", { days: item.days_overdue })
                  : t("tasks.dueToday")}
              </Text>
            </View>
            {item.type === "vaccine" && <Text style={styles.vaccineName}>{item.vaccine}</Text>}
          </TouchableOpacity>
        )}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Text style={styles.emptyText}>No pending tasks</Text>
          </View>
        }
        contentContainerStyle={styles.listContent}
      />
    </View>
  );
}

import { useState } from "react";

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  header: { padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  title: { fontSize: 20, fontWeight: "700", color: "#1B5E20" },
  listContent: { padding: 16 },
  taskCard: {
    flexDirection: "row",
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
  taskIcon: { width: 48, height: 48, borderRadius: 24, backgroundColor: "#E8F5E9", justifyContent: "center", alignItems: "center", marginRight: 16 },
  taskIconText: { fontSize: 24 },
  taskInfo: { flex: 1 },
  taskName: { fontSize: 16, fontWeight: "600", color: "#333" },
  taskDetail: { fontSize: 13, color: "#666", marginTop: 2 },
  vaccineName: { fontSize: 14, fontWeight: "600", color: "#2E7D32", marginLeft: 12 },
  emptyContainer: { flex: 1, justifyContent: "center", alignItems: "center", padding: 32 },
  emptyText: { fontSize: 16, color: "#999" },
});