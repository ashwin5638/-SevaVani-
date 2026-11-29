import { useRouter } from "expo-router";
import { View, Text, TouchableOpacity, StyleSheet, ScrollView, RefreshControl } from "react-native";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { MicButton } from "@/components/MicButton";
import { NetworkBanner } from "@/components/NetworkBanner";
import { api } from "@/api/client";
import { useAuth } from "@/features/auth/useAuth";
import { formatDistanceToNow } from "date-fns";

export default function HomeScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { worker } = useAuth();
  const queryClient = useQueryClient();
  const [refreshing, setRefreshing] = React.useState(false);

  const { data: tasks, isLoading } = useQuery({
    queryKey: ["tasks", "today"],
    queryFn: async () => {
      const res = await api.get("/v1/tasks/today");
      return res.data;
    },
  });

  const { data: visits, isLoading: visitsLoading } = useQuery({
    queryKey: ["visits", "today"],
    queryFn: async () => {
      const res = await api.get("/v1/visits", { params: { limit: 10 } });
      return res.data;
    },
  });

  const handleRecordPress = () => {
    router.push("/record");
  };

  const handleAskPress = () => {
    router.push("/ask");
  };

  const onRefresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["tasks"] });
    await queryClient.invalidateQueries({ queryKey: ["visits"] });
    setRefreshing(false);
  };

  if (!worker) {
    return null;
  }

  return (
    <View style={styles.container}>
      <NetworkBanner />
      <ScrollView
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
        style={styles.scrollView}
        contentContainerStyle={styles.content}
      >
        <View style={styles.header}>
          <Text style={styles.welcome}>{t("home.welcome", { name: worker.name })}</Text>
        </View>

        <View style={styles.section}>
          <MicButton onPress={handleRecordPress} size={120} />
          <Text style={styles.micLabel}>{t("home.tapToRecord")}</Text>
        </View>

        {(tasks?.visits?.length || tasks?.vaccinations?.length) && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>{t("home.todayVisits")}</Text>
            {tasks?.visits?.map((v: any) => (
              <TouchableOpacity
                key={v.id}
                style={styles.taskCard}
                onPress={() => router.push(`/beneficiary/${v.beneficiary_id}`)}
              >
                <Text style={styles.taskName}>{v.beneficiary_name}</Text>
                <Text style={styles.taskDetail}>
                  {v.days_until === 0 ? t("tasks.dueToday") : t("tasks.dueTomorrow")}
                </Text>
              </TouchableOpacity>
            ))}
            {tasks?.vaccinations?.map((v: any) => (
              <TouchableOpacity
                key={v.id}
                style={styles.taskCard}
                onPress={() => router.push(`/beneficiary/${v.beneficiary_id}`)}
              >
                <Text style={styles.taskName}>{v.beneficiary_name}</Text>
                <Text style={styles.taskDetail}>
                  {v.vaccine} - {v.days_overdue > 0 ? t("tasks.overdue", { days: v.days_overdue }) : t("tasks.dueToday")}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        )}

        {visits?.length && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>{t("home.todayVisits")}</Text>
            {visits.map((v: any) => (
              <TouchableOpacity
                key={v.id}
                style={styles.visitCard}
                onPress={() => router.push(`/beneficiary/${v.beneficiary_id}`)}
              >
                <Text style={styles.visitName}>{v.beneficiary_name}</Text>
                <Text style={styles.visitDetail}>
                  {v.gestation_weeks ? `${v.gestation_weeks} weeks` : ""}
                  {v.bp_systolic && v.bp_diastolic ? ` | BP ${v.bp_systolic}/${v.bp_diastolic}` : ""}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        )}

        <TouchableOpacity style={styles.askButton} onPress={handleAskPress}>
          <Text style={styles.askButtonText}>{t("ask.title")}</Text>
        </TouchableOpacity>
      </ScrollView>
    </View>
  );
}

import React from "react";

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  scrollView: { flex: 1 },
  content: { padding: 16, paddingBottom: 100 },
  header: { marginBottom: 24 },
  welcome: { fontSize: 24, fontWeight: "700", color: "#1B5E20" },
  section: { marginBottom: 24 },
  sectionTitle: { fontSize: 18, fontWeight: "600", color: "#333", marginBottom: 12 },
  micLabel: { textAlign: "center", marginTop: 12, color: "#666", fontSize: 14 },
  taskCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 8,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  taskName: { fontSize: 16, fontWeight: "600", color: "#333" },
  taskDetail: { fontSize: 14, color: "#666", marginTop: 4 },
  visitCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 8,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  visitName: { fontSize: 16, fontWeight: "600", color: "#333" },
  visitDetail: { fontSize: 14, color: "#666", marginTop: 4 },
  askButton: {
    backgroundColor: "#2E7D32",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
    marginTop: 16,
  },
  askButtonText: { color: "#fff", fontSize: 16, fontWeight: "600" },
});