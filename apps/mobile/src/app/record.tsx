import { useState, useEffect, useRef } from "react";
import { View, Text, TouchableOpacity, StyleSheet, Alert, ActivityIndicator } from "react-native";
import { useRouter } from "expo-router";
import { useTranslation } from "react-i18next";
import { Audio } from "expo-audio";
import { useHaptics } from "@/hooks/useHaptics";
import { api } from "@/api/client";
import { v4 as uuidv4 } from "uuid";

export default function RecordScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { impactAsync } = useHaptics();

  const [recording, setRecording] = useState(false);
  const [duration, setDuration] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const recorderRef = useRef<Audio.Recording | null>(null);
  const durationIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const noteIdRef = useRef<string>(uuidv4());

  const MAX_DURATION = 60;

  const startRecording = async () => {
    try {
      const permission = await Audio.requestPermissionsAsync();
      if (!permission.granted) {
        Alert.alert(t("common.error"), "Microphone permission required");
        return;
      }

      await impactAsync("heavy");
      noteIdRef.current = uuidv4();

      const recording = await Audio.Recording.createAsync(
        Audio.RecordingOptionsPresets.HIGH_QUALITY
      );
      recorderRef.current = recording;
      setRecording(true);
      setDuration(0);

      durationIntervalRef.current = setInterval(() => {
        setDuration((d) => {
          if (d >= MAX_DURATION) {
            stopRecording();
            return d;
          }
          return d + 1;
        });
      }, 1000);
    } catch (error) {
      Alert.alert(t("common.error"), "Failed to start recording");
    }
  };

  const stopRecording = async () => {
    if (!recorderRef.current) return;

    await impactAsync("medium");
    setRecording(false);

    if (durationIntervalRef.current) {
      clearInterval(durationIntervalRef.current);
      durationIntervalRef.current = null;
    }

    const uri = await recorderRef.current.stopAndUnloadAsync();
    recorderRef.current = null;

    await uploadAudio(uri);
  };

  const uploadAudio = async (uri: string) => {
    setUploading(true);
    setUploadProgress(0);

    try {
      const audioData = await fetch(uri);
      const blob = await audioData.blob();

      const formData = new FormData();
      formData.append("note_id", noteIdRef.current);
      formData.append("duration_sec", duration.toString());
      formData.append("language", "hi"); // TODO: get from worker settings
      formData.append("recorded_at", new Date().toISOString());
      formData.append("audio", {
        uri,
        type: "audio/aac",
        name: `${noteIdRef.current}.aac`,
      } as any);

      await api.post("/v1/voice-notes", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            setUploadProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
          }
        },
      });

      router.push(`/review/${noteIdRef.current}`);
    } catch (error: any) {
      Alert.alert(
        t("record.uploadFailed"),
        "",
        [
          { text: t("common.cancel"), style: "cancel" },
          { text: t("record.retryUpload"), onPress: () => uploadAudio(uri) },
        ]
      );
    } finally {
      setUploading(false);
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
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Text style={styles.backText}>←</Text>
        </TouchableOpacity>
        <Text style={styles.title}>{t("record.startRecording")}</Text>
      </View>

      <View style={styles.centerContainer}>
        {!recording && !uploading && (
          <TouchableOpacity
            style={[
              styles.recordButton,
              { width: 120, height: 120, borderRadius: 60 },
            ]}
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
            style={[
              styles.recordButton,
              styles.recording,
              { width: 120, height: 120, borderRadius: 60 },
            ]}
            onPress={stopRecording}
            activeOpacity={0.9}
          >
            <View style={styles.recordInner}>
              <View style={styles.recordSquare} />
            </View>
          </TouchableOpacity>
        )}

        {uploading && (
          <View style={styles.uploadContainer}>
            <ActivityIndicator size="large" color="#2E7D32" />
            <Text style={styles.uploadText}>{t("record.uploading")} {uploadProgress}%</Text>
          </View>
        )}

        {(recording || uploading) && (
          <Text style={styles.timer}>{formatTime(duration)}</Text>
        )}

        {recording && (
          <Text style={styles.maxDuration}>{t("record.maxDuration")}</Text>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F5F5" },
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
  centerContainer: { flex: 1, justifyContent: "center", alignItems: "center", padding: 32 },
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
  recording: {
    backgroundColor: "#C62828",
    shadowColor: "#C62828",
  },
  recordInner: { justifyContent: "center", alignItems: "center" },
  recordDot: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: "#fff",
  },
  recordSquare: {
    width: 36,
    height: 36,
    borderRadius: 4,
    backgroundColor: "#fff",
  },
  timer: {
    marginTop: 24,
    fontSize: 48,
    fontWeight: "300",
    color: "#333",
    fontFamily: "monospace",
  },
  maxDuration: {
    marginTop: 8,
    fontSize: 14,
    color: "#999",
  },
  uploadContainer: { alignItems: "center" },
  uploadText: { marginTop: 12, fontSize: 16, color: "#666" },
});