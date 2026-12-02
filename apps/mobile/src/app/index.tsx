import React, { useEffect, useState } from 'react';
import { Redirect, useRouter } from 'expo-router';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  RefreshControl,
  ActivityIndicator,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { MicButton } from '@/components/MicButton';
import { NetworkBanner } from '@/components/NetworkBanner';
import { api } from '@/api/client';
import { useAuth, useAuthStore } from '@/hooks/useAuth';
import { borderRadius, colors, spacing } from '@/theme';

export default function HomeScreen() {
  const router = useRouter();
  const { t } = useTranslation();
  const { worker, isInitialized } = useAuth();
  const queryClient = useQueryClient();
  const [refreshing, setRefreshing] = useState(false);
  const [focusedRow, setFocusedRow] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(() => useAuthStore.persist.hasHydrated());

  useEffect(() => {
    const unsubscribe = useAuthStore.persist.onFinishHydration(() => setHydrated(true));
    if (useAuthStore.persist.hasHydrated()) setHydrated(true);
    return unsubscribe;
  }, []);

  const {
    data: tasks,
    isPending: tasksLoading,
    isError: tasksError,
  } = useQuery({
    enabled: hydrated && isInitialized && !!worker,
    queryKey: ['tasks', 'today'],
    queryFn: async () => {
      const res = await api.get('/v1/tasks/today');
      return res.data;
    },
  });

  const {
    data: visits,
    isPending: visitsLoading,
    isError: visitsError,
  } = useQuery({
    enabled: hydrated && isInitialized && !!worker,
    queryKey: ['visits', 'today'],
    queryFn: async () => {
      const res = await api.get('/v1/visits', { params: { date: 'today', limit: 10 } });
      return res.data;
    },
  });

  const { data: pendingReview } = useQuery({
    enabled: hydrated && isInitialized && !!worker,
    queryKey: ['voiceNotes', 'pendingReview'],
    queryFn: async () => {
      const res = await api.get('/v1/voice-notes', {
        params: { status: 'PENDING_REVIEW' },
      });
      return res.data;
    },
  });

  const handleRecordPress = () => {
    router.push('/record');
  };

  const handleAskPress = () => {
    router.push('/ask');
  };

  const onRefresh = async () => {
    setRefreshing(true);
    try {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['tasks'] }),
        queryClient.invalidateQueries({ queryKey: ['visits'] }),
        queryClient.invalidateQueries({ queryKey: ['voiceNotes'] }),
        queryClient.invalidateQueries({ queryKey: ['alerts'] }),
      ]);
    } finally {
      setRefreshing(false);
    }
  };

  if (!hydrated || !isInitialized) {
    return (
      <View style={styles.loading}>
        <ActivityIndicator size="large" color={colors.primary[600]} />
      </View>
    );
  }

  if (!worker) {
    return <Redirect href="/login" />;
  }

  return (
    <SafeAreaView style={styles.container} edges={['top', 'bottom']}>
      <NetworkBanner />
      <ScrollView
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor={colors.primary[600]}
            colors={[colors.primary[600]]}
          />
        }
        style={styles.scrollView}
        contentContainerStyle={styles.content}
      >
        <View style={styles.header}>
          <Text style={styles.welcome}>{t('home.welcome', { name: worker.name })}</Text>
        </View>

        {(pendingReview?.length ?? 0) > 0 && (
          <View style={styles.pendingReviewCard}>
            <Text style={styles.pendingReviewTitle}>
              {t('home.pendingReview', { count: pendingReview.length })}
            </Text>
            {pendingReview.map((note: any) => (
              <TouchableOpacity
                key={note.id}
                style={styles.pendingReviewRow}
                onPress={() => router.push(`/review/${note.id}`)}
                accessibilityRole="button"
                activeOpacity={0.75}
              >
                <Text style={styles.pendingReviewText} numberOfLines={2}>
                  {note.transcript || t('review.needsName')}
                </Text>
                <Text style={styles.pendingReviewAction}>{t('review.open')}</Text>
              </TouchableOpacity>
            ))}
          </View>
        )}

        <View style={styles.recordPanel}>
          <Text style={styles.recordLabel}>{t('home.tapToRecord')}</Text>
          <MicButton
            onPress={handleRecordPress}
            size={76}
            accessibilityLabel={t('home.tapToRecord')}
          />
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{t('home.dueToday')}</Text>
          {tasksLoading ? (
            <ListSkeleton />
          ) : tasksError && !tasks ? (
            <View style={styles.messageSurface}>
              <Text style={styles.emptyText}>{t('common.error')}</Text>
            </View>
          ) : (tasks?.visits?.length ?? 0) + (tasks?.vaccinations?.length ?? 0) > 0 ? (
            <View style={styles.listSurface}>
              {tasks?.visits?.map((v: any) => (
                <TouchableOpacity
                  key={v.id}
                  style={[
                    styles.listRow,
                    focusedRow === `scheduled-visit-${v.id}` && styles.focusedRow,
                  ]}
                  onPress={() => router.push(`/beneficiary/${v.beneficiary_id}`)}
                  onFocus={() => setFocusedRow(`scheduled-visit-${v.id}`)}
                  onBlur={() =>
                    setFocusedRow(current =>
                      current === `scheduled-visit-${v.id}` ? null : current
                    )
                  }
                  accessibilityRole="button"
                  activeOpacity={0.75}
                >
                  <Text style={styles.taskName}>{v.beneficiary_name}</Text>
                  <Text style={styles.taskDetail}>
                    {v.days_until === 0 ? t('tasks.dueToday') : t('tasks.dueTomorrow')}
                  </Text>
                </TouchableOpacity>
              ))}
              {tasks?.vaccinations?.map((v: any) => (
                <TouchableOpacity
                  key={v.id}
                  style={[
                    styles.listRow,
                    focusedRow === `scheduled-vaccine-${v.id}` && styles.focusedRow,
                  ]}
                  onPress={() => router.push(`/beneficiary/${v.beneficiary_id}`)}
                  onFocus={() => setFocusedRow(`scheduled-vaccine-${v.id}`)}
                  onBlur={() =>
                    setFocusedRow(current =>
                      current === `scheduled-vaccine-${v.id}` ? null : current
                    )
                  }
                  accessibilityRole="button"
                  activeOpacity={0.75}
                >
                  <Text style={styles.taskName}>{v.beneficiary_name}</Text>
                  <Text style={styles.taskDetail}>{v.vaccine}</Text>
                  <Text style={styles.taskDetail}>
                    {v.days_overdue > 0
                      ? t('tasks.overdue', { days: v.days_overdue })
                      : t('tasks.dueToday')}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
          ) : (
            <View style={styles.messageSurface}>
              <Text style={styles.emptyText}>{t('home.nothingDueToday')}</Text>
            </View>
          )}
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{t('home.doneToday')}</Text>
          {visitsLoading ? (
            <ListSkeleton />
          ) : visitsError && !visits ? (
            <View style={styles.messageSurface}>
              <Text style={styles.emptyText}>{t('common.error')}</Text>
            </View>
          ) : (visits?.length ?? 0) > 0 ? (
            <View style={styles.listSurface}>
              {visits?.map((v: any) => (
                <TouchableOpacity
                  key={v.id}
                  style={[styles.listRow, focusedRow === `visit-${v.id}` && styles.focusedRow]}
                  onPress={() => router.push(`/beneficiary/${v.beneficiary_id}`)}
                  onFocus={() => setFocusedRow(`visit-${v.id}`)}
                  onBlur={() =>
                    setFocusedRow(current => (current === `visit-${v.id}` ? null : current))
                  }
                  accessibilityRole="button"
                  activeOpacity={0.75}
                >
                  <Text style={styles.visitName}>{v.beneficiary_name}</Text>
                  <View style={styles.visitDetails}>
                    {v.gestation_weeks ? (
                      <Text style={styles.visitDetail}>{v.gestation_weeks} weeks</Text>
                    ) : null}
                    {v.bp_systolic && v.bp_diastolic ? (
                      <Text style={styles.visitDetail}>
                        BP {v.bp_systolic}/{v.bp_diastolic}
                      </Text>
                    ) : null}
                  </View>
                </TouchableOpacity>
              ))}
            </View>
          ) : (
            <View style={styles.messageSurface}>
              <Text style={styles.emptyText}>{t('home.noVisitsCompletedToday')}</Text>
            </View>
          )}
        </View>

        <TouchableOpacity
          style={[styles.askButton, focusedRow === 'ask' && styles.focusedAskButton]}
          onPress={handleAskPress}
          onFocus={() => setFocusedRow('ask')}
          onBlur={() => setFocusedRow(current => (current === 'ask' ? null : current))}
          accessibilityRole="button"
          activeOpacity={0.75}
        >
          <Text style={styles.askButtonText}>{t('ask.title')}</Text>
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const ListSkeleton = () => (
  <View
    style={styles.listSurface}
    accessibilityElementsHidden
    importantForAccessibility="no-hide-descendants"
  >
    {[0, 1, 2].map(row => (
      <View key={row} style={styles.skeletonRow}>
        <View style={styles.skeletonName} />
        <View style={styles.skeletonDetail} />
      </View>
    ))}
  </View>
);

const styles = StyleSheet.create({
  loading: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: colors.background,
  },
  container: { flex: 1, backgroundColor: colors.background },
  scrollView: { flex: 1 },
  content: { paddingHorizontal: spacing.md, paddingTop: spacing.lg, paddingBottom: spacing.xl },
  header: { marginBottom: spacing.md },
  welcome: { fontSize: 24, lineHeight: 31, fontWeight: '700', color: colors.text.primary },
  recordPanel: {
    minHeight: 116,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: spacing.md,
    marginBottom: spacing.xl,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.xl,
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: colors.primary[900],
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 2,
  },
  recordLabel: {
    flex: 1,
    marginRight: spacing.md,
    fontSize: 17,
    lineHeight: 24,
    fontWeight: '600',
    color: colors.text.primary,
  },
  section: { marginBottom: spacing.lg },
  pendingReviewCard: {
    marginBottom: spacing.lg,
    padding: spacing.md,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.lg,
    borderWidth: 1,
    borderColor: colors.warning[500],
  },
  pendingReviewTitle: {
    marginBottom: spacing.xs,
    fontSize: 17,
    lineHeight: 23,
    fontWeight: '700',
    color: colors.text.primary,
  },
  pendingReviewRow: {
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
    paddingVertical: spacing.xs,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: colors.border,
  },
  pendingReviewText: { flex: 1, fontSize: 14, lineHeight: 20, color: colors.text.secondary },
  pendingReviewAction: { color: colors.primary[700], fontSize: 14, fontWeight: '600' },
  sectionTitle: {
    fontSize: 18,
    lineHeight: 24,
    fontWeight: '700',
    color: colors.text.primary,
    marginBottom: spacing.sm,
  },
  listSurface: {
    backgroundColor: colors.surface,
    borderRadius: borderRadius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    overflow: 'hidden',
  },
  listRow: {
    minHeight: 60,
    justifyContent: 'center',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderWidth: 2,
    borderColor: colors.surface,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  focusedRow: { borderColor: colors.primary[900] },
  messageSurface: {
    padding: spacing.md,
    backgroundColor: colors.neutral[100],
    borderRadius: borderRadius.lg,
  },
  emptyText: { color: colors.text.secondary, fontSize: 15, lineHeight: 22 },
  skeletonRow: {
    minHeight: 60,
    justifyContent: 'center',
    paddingHorizontal: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  skeletonName: {
    width: '58%',
    height: 14,
    borderRadius: borderRadius.sm,
    backgroundColor: colors.neutral[200],
  },
  skeletonDetail: {
    width: '35%',
    height: 11,
    marginTop: spacing.xs,
    borderRadius: borderRadius.sm,
    backgroundColor: colors.neutral[100],
  },
  taskName: { fontSize: 16, lineHeight: 22, fontWeight: '600', color: colors.text.primary },
  taskDetail: { fontSize: 14, lineHeight: 20, color: colors.text.secondary, marginTop: spacing.xs },
  visitName: { fontSize: 16, lineHeight: 22, fontWeight: '600', color: colors.text.primary },
  visitDetails: { marginTop: spacing.xs },
  visitDetail: { fontSize: 14, lineHeight: 20, color: colors.text.secondary },
  askButton: {
    minHeight: 48,
    backgroundColor: colors.surface,
    borderColor: colors.primary[600],
    borderWidth: 1,
    borderRadius: borderRadius.md,
    paddingHorizontal: spacing.md,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: spacing.xs,
  },
  askButtonText: { color: colors.primary[700], fontSize: 16, lineHeight: 22, fontWeight: '600' },
  focusedAskButton: {
    borderColor: colors.primary[900],
    backgroundColor: colors.neutral[100],
  },
});
