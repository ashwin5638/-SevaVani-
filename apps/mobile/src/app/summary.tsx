import { useState } from "react";
import { View, Text, TouchableOpacity, StyleSheet, ScrollView, ActivityIndicator, Alert, DatePicker } from "react-native";
import { useTranslation } from "react-i18next";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";
import { format } from "date-fns";

export default function SummaryScreen() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [showDatePicker, setShowDatePicker] = useState(false);

  const { data: summary, isLoading, refetch } = useQuery({
    queryKey: ["summary", format(selectedDate, "yyyy-MM-dd")],
    queryFn: async () => {
      const res = await api.post("/v1/summaries", null, { params: { summary_date: format(selectedDate, "yyyy-MM-dd") } });
      return res.data;
    },
    enabled: false,
  });

  const generateMutation = useMutation({
    mutationFn: (date: Date) => api.post("/v1/summaries", null, { params: { summary_date: format(date, "yyyy-MM-dd") } }),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["summary"] });
      Alert.alert(t("common.success"), t("summary.generated"), [{ text: t("common.ok") }]);
    },
    onError: (error: any) => {
      Alert.alert(t("common.error"), error.response?.data?.error?.message || t("common.error"));
    },
  });

  const handleGenerate = () => {
    generateMutation.mutate(selectedDate);
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("summary.title")}</Text>
      </View>

      <View style={styles.datePickerRow}>
        <TouchableOpacity style={styles.dateButton} onPress={() => setShowDatePicker(true)}>
          <Text style={styles.dateButtonText}>{format(selectedDate, "MMM dd, yyyy")}</Text>
        </TouchableOpacity>
        <TouchableOpacity style={[styles.generateButton, generateMutation.isPending && styles.buttonDisabled]} onPress={handleGenerate} disabled={generateMutation.isPending}>
          {generateMutation.isPending ? <ActivityIndicator color="#fff" /> : <Text style={styles.generateButtonText}>{t("summary.generate")}</Text>}
        </TouchableOpacity>
      </View>

      {summary && (
        <View style={styles.summaryCard}>
          <View style={styles.summaryRow}>
            <View style={styles.summaryItem}>
              <Text style={styles.summaryNumber}>{summary.totals?.visits || 0}</Text>
              <Text style={styles.summaryLabel}>{t("summary.visits", { count: summary.totals?.visits || 0 })}</Text>
            </View>
            <View style={styles.summaryItem}>
              <Text style={styles.summaryNumber}>{summary.totals?.vaccines_given || 0}</Text>
              <Text style={styles.summaryLabel}>{t("summary.vaccines", { count: summary.totals?.vaccines_given || 0 })}</Text>
            </View>
          </View>
          <View style={styles.summaryRow}>
            <View style={styles.summaryItem}>
              <Text style={styles.summaryNumber}>{summary.totals?.alerts_raised || 0}</Text>
              <Text style={styles.summaryLabel}>{t("summary.alerts", { count: summary.totals?.alerts_raised || 0 })}</Text>
            </View>
            <View style={styles.summaryItem}>
              <Text style={styles.summaryNumber}>{summary.totals?.urgent_alerts || 0}</Text>
              <Text style={styles.summaryLabel}>{t("summary.urgentAlerts", { count: summary.totals?.urgent_alerts || 0 })}</Text>
            </View>
          </View>

          {summary.pdf_url && (
            <TouchableOpacity style={styles.pdfButton} onPress={() => {}}>
              <Text style={styles.pdfButtonText}>{t("summary.downloadPDF")}</Text>
            </TouchableOpacity>
          )}
        </View>
      )}

      {showDatePicker && (
        <View style={styles.datePickerOverlay}>
          <View style={styles.datePickerContainer}>
            <DatePicker
              date={selectedDate}
              mode="date"
              onDateChange={setSelectedDate}
              maximumDate={new Date()}
              style={styles.datePicker}
            />
            <TouchableOpacity style={styles.datePickerDone} onPress={() => setShowDatePicker(false)}>
              <Text style={styles.datePickerDoneText}>{t("common.done")}</Text>
            </TouchableOpacity>
          </View>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  content: { padding: 16, paddingBottom: 100 },
  header: { marginBottom: 24 },
  title: { fontSize: 24, fontWeight: "700", color: "#1B5E20" },
  datePickerRow: { flexDirection: "row", gap: 12, marginBottom: 24 },
  dateButton: {
    flex: 1,
    padding: 16,
    backgroundColor: "#fff",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#ddd",
    alignItems: "center",
  },
  dateButtonText: { fontSize: 16, fontWeight: "600", color: "#333" },
  generateButton: {
    flex: 1,
    backgroundColor: "#2E7D32",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
    justifyContent: "center",
  },
  buttonDisabled: { opacity: 0.7 },
  generateButtonText: { color: "#fff", fontSize: 16, fontWeight: "600" },
  summaryCard: { backgroundColor: "#fff", borderRadius: 12, padding: 16 },
  summaryRow: { flexDirection: "row", gap: 12 },
  summaryItem: { flex: 1, alignItems: "center", paddingVertical: 16 },
  summaryNumber: { fontSize: 36, fontWeight: "700", color: "#2E7D32" },
  summaryLabel: { fontSize: 13, color: "#666", marginTop: 4, textAlign: "center" },
  pdfButton: { marginTop: 16, padding: 16, backgroundColor: "#E8F5E9", borderRadius: 8, alignItems: "center" },
  pdfButtonText: { color: "#2E7D32", fontSize: 16, fontWeight: "600" },
  datePickerOverlay: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, backgroundColor: "rgba(0,0,0,0.5)", justifyContent: "flex-end" },
  datePickerContainer: { backgroundColor: "#fff", borderTopLeftRadius: 16, borderTopRightRadius: 16, padding: 16 },
  datePicker: { height: 200 },
  datePickerDone: { marginTop: 16, padding: 16, backgroundColor: "#2E7D32", borderRadius: 8, alignItems: "center" },
  datePickerDoneText: { color: "#fff", fontSize: 16, fontWeight: "600" },
});