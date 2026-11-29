import { useEffect, useState } from "react";
import { View, Text, TouchableOpacity, StyleSheet, Alert, ActivityIndicator, ScrollView, TextInput } from "react-native";
import { useRouter, useLocalSearchParams } from "expo-router";
import { useTranslation } from "react-i18next";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";
import * as Speech from "expo-speech";

type ExtractedVisit = {
  beneficiary_name?: string;
  ward?: string;
  beneficiary_type?: string;
  gestation_weeks?: number;
  bp?: { systolic: number; diastolic: number };
  hemoglobin?: number;
  weight_kg?: number;
  symptoms?: string[];
  ifa_tablets_given?: number;
  vaccines_given?: string[];
  counselling?: string[];
  next_visit?: { relative?: string; date?: string };
};

const STATUS_MESSAGES: Record<string, string> = {
  UPLOADED: "review.processing",
  TRANSCRIBED: "review.extracting",
  EXTRACTED: "review.readyForReview",
  CONFIRMED: "review.readyForReview",
  FAILED: "review.failed",
};

export default function ReviewScreen() {
  const router = useRouter();
  const { noteId } = useLocalSearchParams<{ noteId: string }>();
  const { t } = useTranslation();
  const queryClient = useQueryClient();

  const [editing, setEditing] = useState(false);
  const [localData, setLocalData] = useState<Partial<ExtractedVisit>>({});

  const { data: note, isLoading, refetch } = useQuery({
    queryKey: ["voiceNote", noteId],
    queryFn: async () => {
      const res = await api.get(`/v1/voice-notes/${noteId}`);
      return res.data;
    },
    refetchInterval: (query) =>
      ["EXTRACTED", "CONFIRMED", "FAILED"].includes(query.state.data?.status)
        ? false
        : 1500,
    enabled: !!noteId,
  });

  const confirmMutation = useMutation({
    mutationFn: (data: any) => api.post(`/v1/voice-notes/${noteId}/confirm`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["voiceNote", noteId] });
      queryClient.invalidateQueries({ queryKey: ["tasks"] });
      queryClient.invalidateQueries({ queryKey: ["visits"] });
      Alert.alert(t("common.success"), t("review.confirmDetails"), [{ text: t("common.ok"), onPress: () => router.back() }]);
    },
    onError: (error: any) => {
      Alert.alert(t("common.error"), error.response?.data?.error?.message || t("common.error"));
    },
  });

  useEffect(() => {
    if (note?.status === "EXTRACTED" && note.extraction_json && !editing) {
      setLocalData(note.extraction_json);
      speakAlert(note.extraction_json);
    }
  }, [note?.status, note?.extraction_json]);

  const speakAlert = (extraction: any) => {
    const alerts: string[] = [];
    if (extraction.bp && (extraction.bp.systolic >= 140 || extraction.bp.diastolic >= 90)) {
      alerts.push(t("alerts.bpHigh"));
    }
    if (extraction.hemoglobin && extraction.hemoglobin < 7) {
      alerts.push(t("alerts.hbSevere"));
    }
    if (alerts.length > 0) {
      Speech.speak(alerts.join(". "), { language: "hi-IN" });
    }
  };

  const handleConfirm = () => {
    confirmMutation.mutate({
      extraction_json: localData,
      confidence: 0.8,
    });
  };

  const handleEdit = () => {
    setEditing(true);
  };

  if (isLoading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#2E7D32" />
        <Text style={styles.loadingText}>{t("review.processing")}</Text>
      </View>
    );
  }

  if (!note) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.loadingText}>Note not found</Text>
      </View>
    );
  }

  const statusText = t(STATUS_MESSAGES[note.status] || "review.processing");
  const isExtracted = note.status === "EXTRACTED" || note.status === "CONFIRMED";

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Text style={styles.backText}>←</Text>
        </TouchableOpacity>
        <Text style={styles.title}>{t("review.confirmDetails")}</Text>
      </View>

      <ScrollView style={styles.scrollView} contentContainerStyle={styles.content}>
        <View style={styles.statusCard}>
          <Text style={styles.statusLabel}>{statusText}</Text>
          {note.transcript && (
            <Text style={styles.transcript}>"{note.transcript}"</Text>
          )}
        </View>

        {isExtracted && (
          <>
            {editing ? (
              <EditForm data={localData} onChange={setLocalData} onSave={handleConfirm} onCancel={() => setEditing(false)} t={t} />
            ) : (
              <View style={styles.fieldsContainer}>
                {renderField(t("beneficiary.name"), localData.beneficiary_name, t)}
                {renderField(t("beneficiary.ward"), localData.ward, t)}
                {renderField(t("beneficiary.type"), localData.beneficiary_type, t)}
                {renderField(t("beneficiary.gestation"), localData.gestation_weeks ? `${localData.gestation_weeks} weeks` : null, t)}
                {renderField(t("beneficiary.bp"), localData.bp ? `${localData.bp.systolic}/${localData.bp.diastolic}` : null, t)}
                {renderField(t("beneficiary.hemoglobin"), localData.hemoglobin ? `${localData.hemoglobin} g/dL` : null, t)}
                {renderField(t("beneficiary.weight"), localData.weight_kg ? `${localData.weight_kg} kg` : null, t)}
                {renderArrayField(t("beneficiary.symptoms"), localData.symptoms, t)}
                {renderField(t("beneficiary.ifa"), localData.ifa_tablets_given ? `${localData.ifa_tablets_given} tablets` : null, t)}
                {renderArrayField(t("beneficiary.vaccines"), localData.vaccines_given, t)}
                {renderArrayField(t("beneficiary.counselling"), localData.counselling, t)}
                {renderField(t("beneficiary.nextVisit"), localData.next_visit?.relative || localData.next_visit?.date, t)}

                <TouchableOpacity style={styles.editButton} onPress={handleEdit}>
                  <Text style={styles.editButtonText}>{t("review.editDetails")}</Text>
                </TouchableOpacity>

                <TouchableOpacity style={styles.confirmButton} onPress={handleConfirm} disabled={confirmMutation.isPending}>
                  {confirmMutation.isPending ? <ActivityIndicator color="#fff" /> : <Text style={styles.confirmButtonText}>{t("review.confirmDetails")}</Text>}
                </TouchableOpacity>
              </View>
            )}
          </>
        )}
      </ScrollView>
    </View>
  );
}

function renderField(label: string, value: string | null | undefined, t: any) {
  if (!value) return null;
  return (
    <View key={label} style={styles.fieldRow}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <Text style={styles.fieldValue}>{value}</Text>
    </View>
  );
}

function renderArrayField(label: string, value: string[] | undefined, t: any) {
  if (!value || value.length === 0) return null;
  return (
    <View key={label} style={styles.fieldRow}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <Text style={styles.fieldValue}>{value.join(", ")}</Text>
    </View>
  );
}

function EditForm({ data, onChange, onSave, onCancel, t }: any) {
  const [formData, setFormData] = useState(data);

  return (
    <View style={styles.editForm}>
      <TextInput
        style={styles.textInput}
        placeholder={t("beneficiary.name")}
        value={formData.beneficiary_name || ""}
        onChangeText={(v) => setFormData({ ...formData, beneficiary_name: v })}
      />
      <TextInput
        style={styles.textInput}
        placeholder={t("beneficiary.ward")}
        value={formData.ward || ""}
        onChangeText={(v) => setFormData({ ...formData, ward: v })}
      />
      <TextInput
        style={styles.textInput}
        placeholder={t("beneficiary.gestation")}
        value={formData.gestation_weeks?.toString() || ""}
        onChangeText={(v) => setFormData({ ...formData, gestation_weeks: parseInt(v) || undefined })}
        keyboardType="numeric"
      />
      <View style={styles.editActions}>
        <TouchableOpacity style={styles.cancelButton} onPress={onCancel}>
          <Text style={styles.cancelButtonText}>{t("common.cancel")}</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.saveButton} onPress={() => { onChange(formData); onSave(); }}>
          <Text style={styles.saveButtonText}>{t("common.save")}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  loadingContainer: { flex: 1, justifyContent: "center", alignItems: "center" },
  loadingText: { marginTop: 16, fontSize: 16, color: "#666" },
  header: {
    flexDirection: "row",
    alignItems: "center",
    padding: 16,
    backgroundColor: "#fff",
    borderBottomWidth: 1,
    borderBottomColor: "#eee",
  },
  backButton: { padding: 8 },
  backText: { fontSize: 24, color: "#333" },
  title: { flex: 1, fontSize: 18, fontWeight: "600", color: "#333", textAlign: "center" },
  scrollView: { flex: 1 },
  content: { padding: 16 },
  statusCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  statusLabel: { fontSize: 16, fontWeight: "600", color: "#2E7D32" },
  transcript: { marginTop: 8, fontSize: 14, color: "#666", fontStyle: "italic" },
  fieldsContainer: { gap: 12 },
  fieldRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: "#eee",
  },
  fieldLabel: { fontSize: 14, color: "#666", fontWeight: "500" },
  fieldValue: { fontSize: 14, color: "#333", fontWeight: "600", maxWidth: "60%", textAlign: "right" },
  editButton: {
    backgroundColor: "#fff",
    borderWidth: 1,
    borderColor: "#2E7D32",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
    marginTop: 16,
  },
  editButtonText: { color: "#2E7D32", fontSize: 16, fontWeight: "600" },
  confirmButton: {
    backgroundColor: "#2E7D32",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
    marginTop: 12,
  },
  confirmButtonText: { color: "#fff", fontSize: 16, fontWeight: "600" },
  editForm: { gap: 12 },
  textInput: {
    borderWidth: 1,
    borderColor: "#ddd",
    borderRadius: 12,
    padding: 16,
    fontSize: 16,
    backgroundColor: "#fff",
  },
  editActions: { flexDirection: "row", gap: 12, marginTop: 8 },
  cancelButton: { flex: 1, borderWidth: 1, borderColor: "#ddd", borderRadius: 12, padding: 16, alignItems: "center" },
  cancelButtonText: { color: "#666", fontSize: 16, fontWeight: "600" },
  saveButton: { flex: 1, backgroundColor: "#2E7D32", borderRadius: 12, padding: 16, alignItems: "center" },
  saveButtonText: { color: "#fff", fontSize: 16, fontWeight: "600" },
});