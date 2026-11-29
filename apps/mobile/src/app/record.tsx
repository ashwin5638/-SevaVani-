import { useState, useEffect, useRef } from 'react';
import { View, Text, TouchableOpacity, StyleSheet, Alert, ActivityIndicator } from 'react-native';
import { useRouter } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';
import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
} from 'expo-audio';
import { randomUUID } from 'expo-crypto';
import { useHaptics } from '@/hooks/useHaptics';
import { api } from '@/api/client';
import { borderRadius, colors, spacing } from '@/theme';
import { MicButton } from '@/components/MicButton';

export default function RecordScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { impactAsync } = useHaptics();
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);

  const [recording, setRecording] = useState(false);
  const [duration, setDuration] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [backFocused, setBackFocused] = useState(false);

  const recordingRef = useRef(false);
  const durationRef = useRef(0);
  const durationIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const noteIdRef = useRef<string>('');

  const MAX_DURATION = 60;

  const startRecording = async () => {
    try {
      const permission = await requestRecordingPermissionsAsync();
      if (!permission.granted) {
        Alert.alert(t('common.error'), 'Microphone permission required');
        return;
      }

      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
      await impactAsync('heavy');
      noteIdRef.current = randomUUID();

      await recorder.prepareToRecordAsync();
      recorder.record();

      recordingRef.current = true;
      setRecording(true);
      durationRef.current = 0;
      setDuration(0);

      durationIntervalRef.current = setInterval(() => {
        durationRef.current += 1;
        setDuration(durationRef.current);
        if (durationRef.current >= MAX_DURATION) {
          void stopRecording();
        }
      }, 1000);
    } catch (error) {
      Alert.alert(
        t('common.error'),
        `Failed to start recording: ${error instanceof Error ? error.message : String(error)}`
      );
    }
  };

  const stopRecording = async () => {
    if (!recordingRef.current) return;

    await impactAsync('medium');
    recordingRef.current = false;
    setRecording(false);

    if (durationIntervalRef.current) {
      clearInterval(durationIntervalRef.current);
      durationIntervalRef.current = null;
    }

    try {
      await recorder.stop();
      const uri = recorder.uri;
      if (!uri) throw new Error('Recording URI unavailable');
      await uploadAudio(uri);
    } catch (error) {
      Alert.alert(
        t('common.error'),
        `Failed to stop recording: ${error instanceof Error ? error.message : String(error)}`
      );
    }
  };

  const uploadAudio = async (uri: string) => {
    setUploading(true);
    setUploadProgress(0);

    try {
      const formData = new FormData();
      formData.append('note_id', noteIdRef.current);
      formData.append('duration_sec', durationRef.current.toString());
      formData.append('language', 'hi'); // TODO: get from worker settings
      formData.append('recorded_at', new Date().toISOString());
      formData.append('audio', {
        uri,
        type: 'audio/mp4',
        name: `${noteIdRef.current}.m4a`,
      } as any);

      await api.post('/v1/voice-notes', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: progressEvent => {
          if (progressEvent.total) {
            setUploadProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
          }
        },
      });

      router.push(`/review/${noteIdRef.current}`);
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      Alert.alert(t('record.uploadFailed'), message, [
        { text: t('common.cancel'), style: 'cancel' },
        { text: t('record.retryUpload'), onPress: () => uploadAudio(uri) },
      ]);
    } finally {
      setUploading(false);
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  useEffect(() => {
    return () => {
      if (durationIntervalRef.current) {
        clearInterval(durationIntervalRef.current);
      }
    };
  }, []);

  return (
    <SafeAreaView style={styles.container} edges={['top', 'bottom']}>
      <View style={styles.header}>
        <TouchableOpacity
          onPress={() => router.back()}
          style={[styles.backButton, backFocused && styles.focusedBackButton]}
          accessibilityRole="button"
          accessibilityLabel={t('common.back')}
          focusable
          hitSlop={8}
          onFocus={() => setBackFocused(true)}
          onBlur={() => setBackFocused(false)}
          activeOpacity={0.75}
        >
          <Ionicons name="arrow-back" size={22} color={colors.text.primary} />
        </TouchableOpacity>
        <Text style={styles.title} numberOfLines={1}>
          {t('record.startRecording')}
        </Text>
      </View>

      <View style={styles.centerContainer}>
        {!recording && !uploading && (
          <>
            <Text style={styles.instruction}>{t('home.tapToRecord')}</Text>
            <View style={styles.recordWell}>
              <MicButton
                onPress={startRecording}
                size={120}
                accessibilityLabel={t('record.startRecording')}
              />
            </View>
          </>
        )}

        {recording && (
          <>
            <Text style={styles.instruction}>{t('home.recording')}</Text>
            <View style={styles.recordWell}>
              <MicButton
                onPress={stopRecording}
                size={120}
                recording
                accessibilityLabel={t('record.stopRecording')}
              />
            </View>
          </>
        )}

        {uploading && (
          <View style={styles.uploadContainer}>
            <ActivityIndicator size="large" color={colors.primary[600]} />
            <Text style={styles.uploadText}>
              {t('record.uploading')} {uploadProgress}%
            </Text>
            <View
              style={styles.progressTrack}
              accessibilityRole="progressbar"
              accessibilityValue={{ min: 0, max: 100, now: uploadProgress }}
            >
              <View style={[styles.progressFill, { width: `${uploadProgress}%` }]} />
            </View>
          </View>
        )}

        {(recording || uploading) && <Text style={styles.timer}>{formatTime(duration)}</Text>}

        {recording && <Text style={styles.maxDuration}>{t('record.maxDuration')}</Text>}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
  },
  backButton: {
    width: 44,
    height: 44,
    borderRadius: borderRadius.md,
    borderWidth: 2,
    borderColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  focusedBackButton: { borderColor: colors.primary[900] },
  title: {
    flex: 1,
    marginLeft: spacing.sm,
    fontSize: 20,
    lineHeight: 27,
    fontWeight: '700',
    color: colors.text.primary,
  },
  centerContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: spacing.lg },
  instruction: {
    marginBottom: spacing.lg,
    color: colors.text.secondary,
    textAlign: 'center',
    fontSize: 16,
    lineHeight: 24,
  },
  recordWell: {
    width: 164,
    height: 164,
    borderRadius: 82,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.neutral[100],
    borderWidth: 1,
    borderColor: colors.primary[100],
  },
  timer: {
    marginTop: spacing.lg,
    fontSize: 44,
    lineHeight: 52,
    fontWeight: '600',
    color: colors.text.primary,
    fontVariant: ['tabular-nums'],
  },
  maxDuration: {
    marginTop: spacing.sm,
    fontSize: 14,
    lineHeight: 20,
    color: colors.text.secondary,
  },
  uploadContainer: {
    width: '100%',
    maxWidth: 280,
    alignItems: 'center',
    padding: spacing.lg,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.xl,
    borderWidth: 1,
    borderColor: colors.border,
  },
  uploadText: { marginTop: spacing.md, fontSize: 16, lineHeight: 22, color: colors.text.primary },
  progressTrack: {
    width: '100%',
    height: 8,
    marginTop: spacing.md,
    overflow: 'hidden',
    borderRadius: borderRadius.full,
    backgroundColor: colors.primary[50],
  },
  progressFill: {
    height: '100%',
    borderRadius: borderRadius.full,
    backgroundColor: colors.primary[600],
  },
});
