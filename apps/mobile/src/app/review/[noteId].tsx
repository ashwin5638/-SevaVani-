import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  ActivityIndicator,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import * as Speech from "expo-speech";
import { api } from "@/api/client";
import { borderRadius, colors, spacing } from "@/theme";

type BeneficiaryType = "PREGNANT_WOMAN" | "LACTATING_MOTHER" | "INFANT" | "CHILD";

type ExtractedVisit = {
  ward?: string;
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

type MatchCandidate = {
  id: string;
  name: string;
  type: BeneficiaryType;
  ward: string | null;
  score: number;
};

type MatchResult = {
  status: "MATCHED" | "AMBIGUOUS" | "NOT_FOUND";
  candidates: MatchCandidate[];
};

type VoiceNote = {
  id: string;
  status: string;
  transcript?: string | null;
  confidence?: number | null;
  extraction_json?: (Partial<ExtractedVisit> & {
    beneficiary_name?: string;
    beneficiary_type?: BeneficiaryType;
    match?: MatchResult;
  }) | null;
};

type PersonOption = {
  id: string;
  name: string;
  type: BeneficiaryType;
  ward?: string | null;
};

type HouseholdOption = {
  id: string;
  ward?: string | null;
  head_of_household?: string | null;
};

const BENEFICIARY_TYPES: BeneficiaryType[] = [
  "PREGNANT_WOMAN",
  "LACTATING_MOTHER",
  "INFANT",
  "CHILD",
];

const TYPE_LABELS: Record<BeneficiaryType, string> = {
  PREGNANT_WOMAN: "beneficiary.pregnant",
  LACTATING_MOTHER: "beneficiary.lactating",
  INFANT: "beneficiary.infant",
  CHILD: "beneficiary.child",
};

const STATUS_MESSAGES: Record<string, string> = {
  UPLOADED: "review.processing",
  TRANSCRIBED: "review.extracting",
  EXTRACTED: "review.readyForReview",
  PENDING_REVIEW: "review.pendingReview",
  CONFIRMED: "review.readyForReview",
  FAILED: "review.failed",
};

export default function ReviewScreen() {
  const router = useRouter();
  const { noteId } = useLocalSearchParams<{ noteId: string }>();
  const { t } = useTranslation();
  const queryClient = useQueryClient();

  const [editing, setEditing] = useState(false);
  const [changingPerson, setChangingPerson] = useState(false);
  const [creatingNewPerson, setCreatingNewPerson] = useState(false);
  const [search, setSearch] = useState("");
  const [selectedPerson, setSelectedPerson] = useState<PersonOption | null>(null);
  const [newPersonName, setNewPersonName] = useState("");
  // Never pre-select a category: the worker must explicitly choose it in review.
  const [newPersonType, setNewPersonType] = useState<BeneficiaryType | "">("");
  const [newPersonHouseholdId, setNewPersonHouseholdId] = useState("");
  const [localData, setLocalData] = useState<Partial<ExtractedVisit>>({});
  const [success, setSuccess] = useState<{ name: string; reference?: string } | null>(null);

  const {
    data: note,
    isLoading,
    isError,
  } = useQuery<VoiceNote>({
    queryKey: ["voiceNote", noteId],
    queryFn: async () => {
      const response = await api.get(`/v1/voice-notes/${noteId}`);
      return response.data;
    },
    refetchInterval: query =>
      ["EXTRACTED", "PENDING_REVIEW", "CONFIRMED", "FAILED"].includes(
        query.state.data?.status ?? ""
      )
        ? false
        : 1500,
    enabled: !!noteId,
  });

  const match = note?.extraction_json?.match;
  const matchStatus = match?.status ?? "NOT_FOUND";
  const isReady = note?.status === "EXTRACTED" || note?.status === "PENDING_REVIEW";

  const { data: beneficiaries = [], isPending: beneficiariesLoading } = useQuery<
    PersonOption[]
  >({
    queryKey: ["beneficiaries"],
    queryFn: async () => {
      const response = await api.get("/v1/beneficiaries");
      return response.data;
    },
    enabled: !!isReady && (matchStatus !== "MATCHED" || changingPerson),
  });

  const { data: households = [], isPending: householdsLoading } = useQuery<
    HouseholdOption[]
  >({
    queryKey: ["households"],
    queryFn: async () => {
      const response = await api.get("/v1/households");
      return response.data;
    },
    enabled: !!isReady && creatingNewPerson,
  });

  const filteredBeneficiaries = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    if (!query) return beneficiaries;
    return beneficiaries.filter(person => person.name.toLocaleLowerCase().includes(query));
  }, [beneficiaries, search]);

  useEffect(() => {
    if (!note || !["EXTRACTED", "PENDING_REVIEW", "CONFIRMED"].includes(note.status)) {
      return;
    }

    const extraction = { ...(note.extraction_json ?? {}) };
    const matchResult = extraction.match;
    delete extraction.match;
    delete extraction.beneficiary_name;
    delete extraction.beneficiary_type;
    setLocalData(extraction);

    if (matchResult?.status === "MATCHED" && matchResult.candidates.length > 0) {
      setSelectedPerson(matchResult.candidates[0]);
    } else {
      setSelectedPerson(null);
    }
  }, [note?.id, note?.status, note?.extraction_json]);

  useEffect(() => {
    if (!success) return;
    const timeout = setTimeout(() => router.replace("/"), 3000);
    return () => clearTimeout(timeout);
  }, [router, success]);

  const confirmMutation = useMutation({
    mutationFn: async () => {
      const chosenName = creatingNewPerson
        ? newPersonName.trim()
        : selectedPerson?.name;
      const beneficiaryPayload = creatingNewPerson
        ? {
            create_new_beneficiary: {
              name: newPersonName.trim(),
              type: newPersonType as BeneficiaryType,
              household_id: newPersonHouseholdId,
            },
          }
        : { beneficiary_id: selectedPerson?.id };

      const response = await api.post(`/v1/voice-notes/${noteId}/confirm`, {
        ...beneficiaryPayload,
        extraction_json: localData,
        confidence: note?.confidence ?? 0.8,
      });

      return {
        name: chosenName || t("review.needsName"),
        reference: response.data.visit_reference as string | undefined,
      };
    },
    onSuccess: async result => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["voiceNote", noteId] }),
        queryClient.invalidateQueries({ queryKey: ["voiceNotes"] }),
        queryClient.invalidateQueries({ queryKey: ["visits"] }),
        queryClient.invalidateQueries({ queryKey: ["tasks"] }),
        queryClient.invalidateQueries({ queryKey: ["alerts"] }),
      ]);
      setSuccess(result);
      Speech.speak(t("review.visitSaved", { name: result.name }));
    },
    onError: () => {
      Alert.alert(t("common.error"), t("review.saveFailed"));
    },
  });

  const choosePerson = (person: PersonOption) => {
    setSelectedPerson(person);
    setLocalData(data => ({
      ...data,
      beneficiary_type: person.type,
    }));
    setCreatingNewPerson(false);
    setChangingPerson(false);
    setSearch("");
  };

  const openNewPersonForm = () => {
    setSelectedPerson(null);
    setCreatingNewPerson(true);
    setChangingPerson(false);
    setNewPersonName(note?.extraction_json?.beneficiary_name ?? "");
    setNewPersonType(note?.extraction_json?.beneficiary_type ?? "");
    setNewPersonHouseholdId("");
  };

  const canConfirm =
    !!isReady &&
    !confirmMutation.isPending &&
    (creatingNewPerson
      ? !!newPersonName.trim() && !!newPersonType && !!newPersonHouseholdId
      : !!selectedPerson);

  if (isLoading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={colors.primary[600]} />
        <Text style={styles.loadingText}>{t("review.processing")}</Text>
      </View>
    );
  }

  if (!note || isError) {
    return (
      <View style={styles.centered}>
        <Text style={styles.loadingText}>{t("common.error")}</Text>
      </View>
    );
  }

  const statusText = t(STATUS_MESSAGES[note.status] || "review.processing");

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Text style={styles.backText}>←</Text>
        </TouchableOpacity>
        <Text style={styles.title}>{t("review.confirmDetails")}</Text>
      </View>

      <ScrollView
        style={styles.scrollView}
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.statusCard}>
          <Text style={styles.statusLabel}>{statusText}</Text>
          {note.transcript ? <Text style={styles.transcript}>"{note.transcript}"</Text> : null}
        </View>

        {isReady && (
          <>
            <View style={styles.personCard}>
              {matchStatus === "MATCHED" && selectedPerson && !changingPerson ? (
                <>
                  <Text style={styles.sectionTitle}>{t("review.matchedPerson")}</Text>
                  <Text style={styles.personName}>{selectedPerson.name}</Text>
                  <Text style={styles.personDetail}>
                    {t(TYPE_LABELS[selectedPerson.type as BeneficiaryType])}
                    {selectedPerson.ward ? ` · ${selectedPerson.ward}` : ""}
                  </Text>
                  <TouchableOpacity
                    onPress={() => {
                      setChangingPerson(true);
                      setSelectedPerson(null);
                    }}
                    accessibilityRole="button"
                  >
                    <Text style={styles.linkText}>{t("review.notHerChange")}</Text>
                  </TouchableOpacity>
                </>
              ) : null}

              {matchStatus === "AMBIGUOUS" && !changingPerson && !creatingNewPerson ? (
                <>
                  <Text style={styles.sectionTitle}>{t("review.didYouMean")}</Text>
                  {match?.candidates.map(candidate => (
                    <PersonButton
                      key={candidate.id}
                      person={candidate}
                      selected={selectedPerson?.id === candidate.id}
                      onPress={() => choosePerson(candidate)}
                      t={t}
                    />
                  ))}
                  <TouchableOpacity
                    onPress={() => {
                      setChangingPerson(true);
                      setSelectedPerson(null);
                    }}
                    accessibilityRole="button"
                  >
                    <Text style={styles.linkText}>{t("review.searchBeneficiaries")}</Text>
                  </TouchableOpacity>
                </>
              ) : null}

              {(matchStatus === "NOT_FOUND" ||
                changingPerson ||
                (matchStatus === "MATCHED" && !selectedPerson)) &&
              !creatingNewPerson ? (
                <>
                  <Text style={styles.sectionTitle}>{t("review.whoIsThis")}</Text>
                  <TextInput
                    style={styles.input}
                    value={search}
                    onChangeText={setSearch}
                    placeholder={t("review.searchBeneficiaries")}
                    autoCapitalize="none"
                  />
                  {beneficiariesLoading ? (
                    <ActivityIndicator color={colors.primary[600]} />
                  ) : (
                    filteredBeneficiaries.map(person => (
                      <PersonButton
                        key={person.id}
                        person={person}
                        selected={selectedPerson?.id === person.id}
                        onPress={() => choosePerson(person)}
                        t={t}
                      />
                    ))
                  )}
                  <TouchableOpacity
                    style={styles.outlineButton}
                    onPress={openNewPersonForm}
                    accessibilityRole="button"
                  >
                    <Text style={styles.outlineButtonText}>{t("review.newPerson")}</Text>
                  </TouchableOpacity>
                </>
              ) : null}

              {creatingNewPerson ? (
                <>
                  <Text style={styles.sectionTitle}>{t("review.newPerson")}</Text>
                  <TextInput
                    style={styles.input}
                    value={newPersonName}
                    onChangeText={setNewPersonName}
                    placeholder={t("review.personName")}
                  />
                  <Text style={styles.fieldLabel}>{t("review.chooseType")}</Text>
                  <View style={styles.choiceRow}>
                    {BENEFICIARY_TYPES.map(type => (
                      <TouchableOpacity
                        key={type}
                        style={[
                          styles.choice,
                          newPersonType === type && styles.choiceSelected,
                        ]}
                        onPress={() => setNewPersonType(type)}
                        accessibilityRole="button"
                      >
                        <Text
                          style={[
                            styles.choiceText,
                            newPersonType === type && styles.choiceTextSelected,
                          ]}
                        >
                          {t(TYPE_LABELS[type])}
                        </Text>
                      </TouchableOpacity>
                    ))}
                  </View>
                  <Text style={styles.fieldLabel}>{t("review.chooseHousehold")}</Text>
                  {householdsLoading ? (
                    <ActivityIndicator color={colors.primary[600]} />
                  ) : households.length === 0 ? (
                    <Text style={styles.helperText}>{t("review.noHouseholds")}</Text>
                  ) : (
                    households.map(household => (
                      <TouchableOpacity
                        key={household.id}
                        style={[
                          styles.householdChoice,
                          newPersonHouseholdId === household.id &&
                            styles.householdChoiceSelected,
                        ]}
                        onPress={() => setNewPersonHouseholdId(household.id)}
                        accessibilityRole="button"
                      >
                        <Text style={styles.householdName}>
                          {household.head_of_household || household.ward || t("review.chooseHousehold")}
                        </Text>
                        {household.ward ? (
                          <Text style={styles.personDetail}>{household.ward}</Text>
                        ) : null}
                      </TouchableOpacity>
                    ))
                  )}
                  <TouchableOpacity
                    onPress={() => {
                      setCreatingNewPerson(false);
                      setChangingPerson(true);
                    }}
                    accessibilityRole="button"
                  >
                    <Text style={styles.linkText}>{t("common.cancel")}</Text>
                  </TouchableOpacity>
                </>
              ) : null}
            </View>

            {editing ? (
              <EditForm data={localData} onChange={setLocalData} t={t} />
            ) : (
              <View style={styles.fieldsCard}>
                {renderField(t("beneficiary.ward"), localData.ward)}
                {renderField(
                  t("beneficiary.gestation"),
                  localData.gestation_weeks ? `${localData.gestation_weeks} weeks` : null
                )}
                {renderField(
                  t("beneficiary.bp"),
                  localData.bp
                    ? `${localData.bp.systolic}/${localData.bp.diastolic}`
                    : null
                )}
                {renderField(
                  t("beneficiary.hemoglobin"),
                  localData.hemoglobin ? `${localData.hemoglobin} g/dL` : null
                )}
                {renderField(
                  t("beneficiary.weight"),
                  localData.weight_kg ? `${localData.weight_kg} kg` : null
                )}
                {renderArrayField(t("beneficiary.symptoms"), localData.symptoms)}
                {renderArrayField(t("beneficiary.vaccines"), localData.vaccines_given)}
                {renderArrayField(t("beneficiary.counselling"), localData.counselling)}
                {renderField(
                  t("beneficiary.nextVisit"),
                  localData.next_visit?.relative || localData.next_visit?.date
                )}
                <TouchableOpacity
                  style={styles.outlineButton}
                  onPress={() => setEditing(true)}
                  accessibilityRole="button"
                >
                  <Text style={styles.outlineButtonText}>{t("review.editDetails")}</Text>
                </TouchableOpacity>
              </View>
            )}

            {editing ? (
              <View style={styles.editActions}>
                <TouchableOpacity
                  style={styles.outlineButton}
                  onPress={() => setEditing(false)}
                  accessibilityRole="button"
                >
                  <Text style={styles.outlineButtonText}>{t("common.cancel")}</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.outlineButton}
                  onPress={() => setEditing(false)}
                  accessibilityRole="button"
                >
                  <Text style={styles.outlineButtonText}>{t("common.done")}</Text>
                </TouchableOpacity>
              </View>
            ) : null}

            <TouchableOpacity
              style={[styles.confirmButton, !canConfirm && styles.disabledButton]}
              onPress={() => confirmMutation.mutate()}
              disabled={!canConfirm}
              accessibilityRole="button"
            >
              {confirmMutation.isPending ? (
                <ActivityIndicator color={colors.text.inverse} />
              ) : (
                <Text style={styles.confirmButtonText}>{t("review.confirmDetails")}</Text>
              )}
            </TouchableOpacity>
          </>
        )}
      </ScrollView>

      {success ? (
        <View style={styles.successOverlay}>
          <View style={styles.successCard}>
            <View style={styles.successCheck}>
              <Text style={styles.successCheckText}>✓</Text>
            </View>
            <Text style={styles.successTitle}>
              {t("review.visitSaved", { name: success.name })}
            </Text>
            {success.reference ? (
              <Text style={styles.successReference}>
                {t("review.visitReference", { reference: success.reference })}
              </Text>
            ) : null}
          </View>
        </View>
      ) : null}
    </View>
  );
}

function PersonButton({
  person,
  selected,
  onPress,
  t,
}: {
  person: PersonOption;
  selected: boolean;
  onPress: () => void;
  t: (key: string) => string;
}) {
  return (
    <TouchableOpacity
      style={[styles.personButton, selected && styles.personButtonSelected]}
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected }}
    >
      <View style={styles.personButtonText}>
        <Text style={styles.personName}>{person.name}</Text>
        {person.ward ? <Text style={styles.personDetail}>{person.ward}</Text> : null}
      </View>
      <Text style={styles.personType}>
        {person.type ? t(TYPE_LABELS[person.type]) : ""}
      </Text>
    </TouchableOpacity>
  );
}

function EditForm({
  data,
  onChange,
  t,
}: {
  data: Partial<ExtractedVisit>;
  onChange: (update: (current: Partial<ExtractedVisit>) => Partial<ExtractedVisit>) => void;
  t: (key: string) => string;
}) {
  return (
    <View style={styles.fieldsCard}>
      <TextInput
        style={styles.input}
        placeholder={t("beneficiary.ward")}
        value={data.ward ?? ""}
        onChangeText={ward => onChange(current => ({ ...current, ward }))}
      />
      <TextInput
        style={styles.input}
        placeholder={t("beneficiary.gestation")}
        value={data.gestation_weeks?.toString() ?? ""}
        keyboardType="numeric"
        onChangeText={value =>
          onChange(current => ({
            ...current,
            gestation_weeks: value ? Number.parseInt(value, 10) || undefined : undefined,
          }))
        }
      />
      <TextInput
        style={styles.input}
        placeholder={t("beneficiary.bp")}
        value={
          data.bp ? `${data.bp.systolic}/${data.bp.diastolic}` : ""
        }
        onChangeText={value => {
          const [systolic, diastolic] = value.split("/").map(part => Number.parseInt(part, 10));
          onChange(current => ({
            ...current,
            bp:
              Number.isFinite(systolic) && Number.isFinite(diastolic)
                ? { systolic, diastolic }
                : undefined,
          }));
        }}
      />
      <TextInput
        style={styles.input}
        placeholder={t("beneficiary.hemoglobin")}
        value={data.hemoglobin?.toString() ?? ""}
        keyboardType="decimal-pad"
        onChangeText={value =>
          onChange(current => ({
            ...current,
            hemoglobin: value ? Number.parseFloat(value) || undefined : undefined,
          }))
        }
      />
      <TextInput
        style={styles.input}
        placeholder={t("beneficiary.weight")}
        value={data.weight_kg?.toString() ?? ""}
        keyboardType="decimal-pad"
        onChangeText={value =>
          onChange(current => ({
            ...current,
            weight_kg: value ? Number.parseFloat(value) || undefined : undefined,
          }))
        }
      />
    </View>
  );
}

function renderField(label: string, value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return null;
  return (
    <View key={label} style={styles.fieldRow}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <Text style={styles.fieldValue}>{value}</Text>
    </View>
  );
}

function renderArrayField(label: string, value: string[] | undefined) {
  if (!value || value.length === 0) return null;
  return renderField(label, value.join(", "));
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  centered: { flex: 1, justifyContent: "center", alignItems: "center" },
  loadingText: { marginTop: spacing.sm, fontSize: 16, color: colors.text.secondary },
  header: {
    flexDirection: "row",
    alignItems: "center",
    padding: spacing.md,
    backgroundColor: colors.surface,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  backButton: { padding: spacing.xs },
  backText: { fontSize: 24, color: colors.text.primary },
  title: {
    flex: 1,
    fontSize: 18,
    fontWeight: "700",
    color: colors.text.primary,
    textAlign: "center",
  },
  scrollView: { flex: 1 },
  content: { padding: spacing.md, paddingBottom: spacing.xl },
  statusCard: {
    padding: spacing.md,
    marginBottom: spacing.md,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  statusLabel: { fontSize: 16, fontWeight: "700", color: colors.primary[700] },
  transcript: { marginTop: spacing.sm, fontSize: 14, lineHeight: 21, color: colors.text.secondary },
  personCard: {
    padding: spacing.md,
    marginBottom: spacing.md,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  sectionTitle: {
    marginBottom: spacing.sm,
    fontSize: 17,
    lineHeight: 23,
    fontWeight: "700",
    color: colors.text.primary,
  },
  personName: { fontSize: 17, fontWeight: "700", color: colors.text.primary },
  personDetail: { marginTop: 2, fontSize: 13, color: colors.text.secondary },
  linkText: {
    alignSelf: "flex-start",
    marginTop: spacing.sm,
    color: colors.primary[700],
    fontSize: 14,
    fontWeight: "600",
  },
  personButton: {
    minHeight: 64,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: spacing.sm,
    padding: spacing.sm,
    marginTop: spacing.xs,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: borderRadius.md,
    backgroundColor: colors.surface,
  },
  personButtonSelected: {
    borderColor: colors.primary[600],
    backgroundColor: colors.neutral[100],
  },
  personButtonText: { flex: 1 },
  personType: { maxWidth: "45%", fontSize: 12, color: colors.text.secondary, textAlign: "right" },
  input: {
    minHeight: 48,
    paddingHorizontal: spacing.sm,
    marginTop: spacing.sm,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: borderRadius.md,
    color: colors.text.primary,
    fontSize: 15,
  },
  outlineButton: {
    minHeight: 44,
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: spacing.md,
    marginTop: spacing.sm,
    borderWidth: 1,
    borderColor: colors.primary[600],
    borderRadius: borderRadius.md,
  },
  outlineButtonText: { color: colors.primary[700], fontSize: 15, fontWeight: "600" },
  fieldsCard: {
    gap: spacing.xs,
    padding: spacing.md,
    marginBottom: spacing.md,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  fieldRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: spacing.sm,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  fieldLabel: { marginTop: spacing.sm, fontSize: 14, fontWeight: "600", color: colors.text.secondary },
  fieldValue: {
    maxWidth: "60%",
    fontSize: 14,
    fontWeight: "600",
    color: colors.text.primary,
    textAlign: "right",
  },
  choiceRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.xs, marginTop: spacing.xs },
  choice: {
    paddingVertical: spacing.xs,
    paddingHorizontal: spacing.sm,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: borderRadius.full,
  },
  choiceSelected: { backgroundColor: colors.primary[600], borderColor: colors.primary[600] },
  choiceText: { fontSize: 12, color: colors.text.secondary },
  choiceTextSelected: { color: colors.text.inverse, fontWeight: "600" },
  householdChoice: {
    padding: spacing.sm,
    marginTop: spacing.xs,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: borderRadius.md,
  },
  householdChoiceSelected: { borderColor: colors.primary[600], backgroundColor: colors.neutral[100] },
  householdName: { fontSize: 14, fontWeight: "600", color: colors.text.primary },
  helperText: { marginTop: spacing.sm, fontSize: 14, lineHeight: 20, color: colors.text.secondary },
  editActions: { flexDirection: "row", gap: spacing.sm, marginBottom: spacing.sm },
  confirmButton: {
    minHeight: 52,
    justifyContent: "center",
    alignItems: "center",
    padding: spacing.md,
    marginTop: spacing.sm,
    backgroundColor: colors.primary[700],
    borderRadius: borderRadius.md,
  },
  disabledButton: { opacity: 0.45 },
  confirmButtonText: { color: colors.text.inverse, fontSize: 16, fontWeight: "700" },
  successOverlay: {
    ...StyleSheet.absoluteFill,
    justifyContent: "center",
    alignItems: "center",
    padding: spacing.lg,
    backgroundColor: "rgba(0,0,0,0.35)",
  },
  successCard: {
    width: "100%",
    alignItems: "center",
    padding: spacing.xl,
    backgroundColor: colors.surface,
    borderRadius: borderRadius.xl,
  },
  successCheck: {
    width: 64,
    height: 64,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: spacing.md,
    backgroundColor: colors.success[100],
    borderRadius: borderRadius.full,
  },
  successCheckText: { color: colors.success[700], fontSize: 36, fontWeight: "700" },
  successTitle: {
    fontSize: 18,
    lineHeight: 25,
    fontWeight: "700",
    color: colors.text.primary,
    textAlign: "center",
  },
  successReference: { marginTop: spacing.xs, fontSize: 14, color: colors.text.secondary },
});
