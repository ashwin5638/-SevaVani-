import { useState, useEffect, useRef } from "react";
import { View, Text, TouchableOpacity, StyleSheet, Alert, ActivityIndicator, ScrollView } from "react-native";
import { useTranslation } from "react-i18next";
import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
} from "expo-audio";
import { randomUUID } from "expo-crypto";
import { useHaptics } from "@/hooks/useHaptics";
import { api } from "@/api/client";

export default function AskScreen() {
  const { t } = useTranslation();
  const { impactAsync } = useHaptics();
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);

  const [recording, setRecording] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [answer, setAnswer] = useState<string | null>(null);
  const [duration, setDuration] = useState(0);

  const recordingRef = useRef(false);
  const durationRef = useRef(0);
  const durationIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const noteIdRef = useRef<string>("");

  const MAX_DURATION = 30;

  const startRecording = async () => {
    try {
      const permission = await requestRecordingPermissionsAsync();
      if (!permission.granted) {
        Alert.alert(t("common.error"), "Microphone permission required");
        return;
      }

      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
      await impactAsync("heavy");
      noteIdRef.current = randomUUID();

      await recorder.prepareToRecordAsync();
      recorder.record();

      recordingRef.current = true;
      setRecording(true);
      durationRef.current = 0;
      setDuration(0);
      setAnswer(null);

      durationIntervalRef.current = setInterval(() => {
        durationRef.current += 1;
        setDuration(durationRef.current);
        if (durationRef.current >= MAX_DURATION) {
          void stopRecording();
        }
      }, 1000);
    } catch (error) {
      Alert.alert(
        t("common.error"),
        `Failed to start recording: ${error instanceof Error ? error.message : String(error)}`
      );
    }
  };

  const stopRecording = async () => {
    if (!recordingRef.current) return;

    await impactAsync("medium");
    recordingRef.current = false;
    setRecording(false);
    setProcessing(true);

    if (durationIntervalRef.current) {
      clearInterval(durationIntervalRef.current);
      durationIntervalRef.current = null;
    }

    try {
      await recorder.stop();
      const uri = recorder.uri;
      if (!uri) throw new Error("Recording URI unavailable");
      await processQuery(uri);
    } catch (error) {
      setProcessing(false);
      Alert.alert(
        t("common.error"),
        `Failed to process recording: ${error instanceof Error ? error.message : String(error)}`
      );
    }
  };

  const processQuery = async (uri: string) => {
    try {
      const formData = new FormData();
      formData.append("note_id", noteIdRef.current);
      formData.append("duration_sec", durationRef.current.toString());
      formData.append("language", "hi");
      formData.append("audio", {
        uri,
        type: "audio/mp4",
        name: `${noteIdRef.current}.m4a`,
      } as any);

      const res = await api.post("/v1/voice-query", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setAnswer(res.data.answer_text);
    } catch (error: any) {
      Alert.alert(t("common.error"), error.response?.data?.error?.message || t("common.error"));
    } finally {
      setProcessing(false);
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  useEffect(() => {
    return () => {
      if (durationIntervalRef.current) {
        clearInterval(durationIntervalRef.current);
      }
    };
  }, []);

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t("ask.title")}</Text>
      </View>

      <ScrollView style={styles.scrollView} contentContainerStyle={styles.content}>
        <View style={styles.centerContainer}>
          {!recording && !processing && !answer && (
            <TouchableOpacity
              style={[styles.recordButton, { width: 120, height: 120, borderRadius: 60 }]}
              onPress={startRecording}
              activeOpacity={0.9}
            >
              <View style={styles.recordInner}>
                <View style={styles.recordDot} />
              </View>
            </TouchableOpacity>
          )}

          {recording && (
            <TouchableOpacity
              style={[styles.recordButton, styles.recording, { width: 120, height: 120, borderRadius: 60 }]}
              onPress={stopRecording}
              activeOpacity={0.9}
            >
              <View style={styles.recordInner}>
                <View style={styles.recordSquare} />
              </View>
            </TouchableOpacity>
          )}

          {processing && (
            <View style={styles.processingContainer}>
              <ActivityIndicator size="large" color="#2E7D32" />
              <Text style={styles.processingText}>{t("ask.processing")}</Text>
            </View>
          )}

          {(recording || processing) && (
            <Text style={styles.timer}>{formatTime(duration)}</Text>
          )}

          {answer && (
            <View style={styles.answerContainer}>
              <Text style={styles.answerLabel}>{t("ask.answer")}</Text>
              <Text style={styles.answerText}>{answer}</Text>
              <TouchableOpacity style={styles.newQuestionButton} onPress={() => setAnswer(null)}>
                <Text style={styles.newQuestionButtonText}>{t("ask.newQuestion")}</Text>
              </TouchableOpacity>
            </View>
          )}
        </View>

        <View style={styles.examplesContainer}>
          <Text style={styles.examplesTitle}>{t("ask.examples")}</Text>
          <View style={styles.examplesList}>
            {[
              "Who has pending vaccines today?",
              "Who has visits due this week?",
              "List pregnant women in my area",
              "Any high risk alerts?",
            ].map((q, i) => (
              <TouchableOpacity key={i} style={styles.exampleChip} onPress={() => setAnswer(q)}>
                <Text style={styles.exampleChipText}>{q}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
  header: { padding: 16, backgroundColor: "#fff", borderBottomWidth: 1, borderBottomColor: "#eee" },
  title: { fontSize: 20, fontWeight: "700", color: "#1B5E20" },
  scrollView: { flex: 1 },
  content: { padding: 16, paddingBottom: 100 },
  centerContainer: { alignItems: "center", marginBottom: 32 },
  recordButton: {
    backgroundColor: "#2E7D32",
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#2E7D32",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 6,
  },
  recording: { backgroundColor: "#C62828", shadowColor: "#C62828" },
  recordInner: { justifyContent: "center", alignItems: "center" },
  recordDot: { width: 48, height: 48, borderRadius: 24, backgroundColor: "#fff" },
  recordSquare: { width: 36, height: 36, borderRadius: 4, backgroundColor: "#fff" },
  timer: { marginTop: 24, fontSize: 48, fontWeight: "300", color: "#333", fontFamily: "monospace" },
  processingContainer: { alignItems: "center" },
  processingText: { marginTop: 12, fontSize: 16, color: "#666" },
  answerContainer: { width: "100%", backgroundColor: "#E8F5E9", borderRadius: 12, padding: 16 },
  answerLabel: { fontSize: 14, fontWeight: "600", color: "#2E7D32", marginBottom: 8 },
  answerText: { fontSize: 16, color: "#333", lineHeight: 24 },
  newQuestionButton: { marginTop: 12, paddingVertical: 8, paddingHorizontal: 16, backgroundColor: "#fff", borderRadius: 8 },
  newQuestionButtonText: { color: "#2E7D32", fontWeight: "600" },
  examplesContainer: { width: "100%" },
  examplesTitle: { fontSize: 14, fontWeight: "600", color: "#666", marginBottom: 12 },
  examplesList: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  exampleChip: { paddingHorizontal: 12, paddingVertical: 8, backgroundColor: "#fff", borderRadius: 20, borderWidth: 1, borderColor: "#ddd" },
  exampleChipText: { fontSize: 13, color: "#333" },
});
