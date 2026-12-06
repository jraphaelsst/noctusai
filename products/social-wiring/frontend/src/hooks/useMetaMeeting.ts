/**
 * Weekly One x Senseys meeting hooks ("Semana por imóvel", Meta > Anúncios) —
 * roadmap `meta-ads-intelligence`, slice F1-D. Contract (single source of truth):
 * `products/social-wiring/projects/meta-ads-meeting-brief-CONTRACT.md`, served by
 * `/api/meta/ads/meetings`.
 *
 * Reads come from STORED data (the backend never calls Graph). Money is integer
 * cents, percentages are numbers in percent, dates are ISO `YYYY-MM-DD`.
 *
 * Server-state contract (KB § PATTERNS/frontend/lying-loading-state.md,
 * mutation-cache-writes.md): `showSkeleton` / `isRefreshing` are two signals off
 * `data`, never `isLoading`; every write puts what it knows into every entry it
 * touches (open meeting -> the week's brief; decision -> every brief + the
 * meeting detail; outcome -> optimistic status then the server's graded item;
 * feedback -> the meeting detail), then settles in the background.
 */
import { useQuery, keepPreviousData } from "@tanstack/react-query";
import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { ApiError } from "@noctusai/lib";
import { api } from "@noctusai/seed/infra";

// ─── Types (mirror the contract) ────────────────────────────────────────────

export type Party = "senseys" | "one" | "ambos";
export type AlertSeverity = "info" | "warn" | "red";
export type DecisionStatus = "open" | "done" | "not_done" | "cancelled" | "graded";
export type Outcome = "done" | "not_done" | "cancelled";
export type Quality = "bom" | "misto" | "ruim";

export interface MeetingThresholds {
  frequency_warn: number;
  frequency_red: number;
  days_in_group_warn: number;
  spend_share_group_pct: number;
  hook_rate_min_pct: number;
  min_spend_cents: number;
  min_days_in_group: number;
  cpl_target_cents: number | null;
  cpl_target_by_code: Record<string, number>;
  leads_objective: string;
  decisions_lookback_days: number;
  /** Python weekday: Monday = 0 ... Sunday = 6 (default 4 = Friday). */
  week_start_weekday: number;
}

export interface MeetingConfig {
  version: number;
  fingerprint: string;
  thresholds: MeetingThresholds;
}

export interface BriefAlert {
  code: string;
  severity: AlertSeverity;
  numbers: Record<string, number | string | null>;
  message?: string;
}

export interface BriefGroup {
  campaign_id: string | null;
  campaign_name: string | null;
  adset_id: string | null;
  adset_name: string | null;
  properties_in_group: number;
}

export interface BriefFrequency {
  value: number | null;
  basis: "ad" | "worst_ad" | null;
  reason: string | null;
  partial_window: boolean;
}

export interface BriefProperty {
  property_code: string;
  key_source: string;
  key_flags: string[];
  group: BriefGroup;
  days_in_group: number | null;
  group_spend_cents: number;
  group_spend_share_pct: number | null;
  week: {
    spend_cents: number;
    leads: number;
    cpl_cents: number | null;
    link_ctr_pct: number | null;
    hook_rate_pct: number | null;
    days_with_data: number;
  };
  frequency_period: number | null;
  frequency: BriefFrequency;
  guard: { no_chance_yet: boolean };
  alerts: BriefAlert[];
}

export interface DecisionTrigger {
  metric: string;
  value: number | null;
  window: string | null;
  source: string | null;
  captured_at: string | null;
  definition_version: string | number | null;
}

export interface DecisionGrade {
  grade: "improved" | "worsened" | "unchanged" | "insufficient_data";
  delta: number | null;
  delta_pct: number | null;
  after_value: number | null;
  after_window: string | null;
  reason: string | null;
}

export interface DecisionItem {
  id: string;
  session_id: string;
  kind: string;
  reason_code: string;
  text: string | null;
  owner_party: Party;
  owner_role: string | null;
  due_on: string | null;
  review_on: string | null;
  status: DecisionStatus;
  created_at: string | null;
  subjects: { kind: "imovel" | "grupo" | "conta"; ref: string }[];
  trigger: DecisionTrigger | null;
  overdue: boolean;
  follow_up_flagged: boolean;
  due_for_review: boolean;
  grade: DecisionGrade | null;
  grade_preview: DecisionGrade | null;
}

export interface DecisionsSection {
  as_of: string;
  open: number;
  overdue: string[];
  due_for_review: string[];
  items: DecisionItem[];
}

/** `aberta` until a close event is the latest one; a closed meeting refuses new decisions and feedback. */
export type MeetingStatus = "aberta" | "encerrada";

export interface MeetingState {
  status: MeetingStatus;
  closed_at: string | null;
  /** The user id that closed it (no name is ever shown). null for an open meeting or a service-key close. */
  closed_by: string | null;
}

export interface MeetingRef extends MeetingState {
  id: string;
  week_start: string;
  captured_at: string | null;
  snapshot: boolean;
}

export interface MeetingBrief {
  schema: string;
  week: { start: string; end: string; days: number; timezone: string; timezone_source: string };
  config: MeetingConfig;
  source: { live_graph: boolean; generated_at: string };
  coverage: { status: "complete" | "partial"; history_since?: string | null; window_missing_days?: number };
  totals: {
    spend_cents: number;
    attributed_spend_cents: number;
    unattributed_spend_cents: number;
    leads: number;
    leads_spend_cents: number;
    cpl_cents: number | null;
  };
  properties: BriefProperty[];
  other_objectives: { property_code: string; objective: string; spend_cents: number }[];
  unattributed: { spend_cents: number; ads: { ad_id: string; ad_name: string | null; spend_cents: number }[] };
  previous_week_start: string | null;
  alerts_summary: { by_code: Record<string, number>; properties_with_alert: number };
  meeting: MeetingRef | null;
  decisions: DecisionsSection;
}

export interface MeetingListEntry {
  id: string;
  week_start: string;
  week_end: string;
  captured_at: string | null;
  config_version: number;
  config_fingerprint: string;
}

export interface FeedbackEntry {
  /** null while the write is only in the cache (the settle refetch brings the real id). */
  id: string | null;
  quality: Quality;
  reason: string;
  created_at: string | null;
}

export interface MeetingDetail {
  meeting: Partial<MeetingState> & Record<string, unknown>;
  decisions: DecisionItem[];
  feedback: Record<string, FeedbackEntry>;
}

export interface OpenMeetingResult {
  meeting: {
    id: string;
    week_start: string;
    week_end: string;
    held_at: string | null;
    config_version: number;
    config_fingerprint: string;
  };
  housekeeping: { graded: string[]; flagged_overdue: string[] };
}

export interface DecisionInput {
  kind: string;
  reason_code: string;
  owner_party: Party;
  owner_role?: string;
  property_code?: string;
  group_id?: string;
  due_on?: string;
  text?: string;
  trigger_metric?: string;
}

// ─── Vocabularies (backend `meeting_vocab.py`; the contract lists the kinds, the reasons live there) ──

export const DECISION_KINDS = [
  "manter",
  "trocar_imovel",
  "trocar_criativo",
  "mover_grupo",
  "pausar",
  "mudar_verba",
  "novo_grupo",
  "testar_formato",
  "pedir_material",
  "pedir_acesso",
  "corrigir_cadastro",
  "acao_comercial",
] as const;

export const DECISION_REASONS = [
  "frequencia",
  "custo",
  "volume_corretor",
  "concentracao_verba",
  "vendido",
  "proposta",
  "sem_material",
  "rodizio",
  "promocao",
  "teste",
  "sem_chance_ainda",
  "qualidade_leads",
  "outro",
] as const;

export const QUALITY_VALUES: readonly Quality[] = ["bom", "misto", "ruim"];
export const QUALITY_REASONS = [
  "perfil_errado",
  "mcmv_faixa",
  "nao_responde",
  "agendou_visita",
  "so_pesquisando",
  "sem_retorno",
  "outro",
] as const;

// ─── Week math (Fri -> Thu by default; weekday = Python's, Monday = 0) ──────

function pad(n: number): string {
  return String(n).padStart(2, "0");
}

/** Local calendar date as `YYYY-MM-DD` (never `toISOString`, which shifts to UTC). */
export function toIsoDay(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function fromIsoDay(iso: string): Date {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Date(y, m - 1, d);
}

export function addDays(iso: string, days: number): string {
  const d = fromIsoDay(iso);
  d.setDate(d.getDate() + days);
  return toIsoDay(d);
}

/** Start of the week (`weekday` .. +6) that contains `today`. */
export function weekStartContaining(today: Date, weekday = 4): string {
  const pyWeekday = (today.getDay() + 6) % 7;
  const back = (pyWeekday - weekday + 7) % 7;
  return addDays(toIsoDay(today), -back);
}

/** True when the week starting at `weekStart` has not started yet (the server answers 422). */
export function isFutureWeek(weekStart: string, today: Date): boolean {
  return weekStart > toIsoDay(today);
}

// ─── Errors ─────────────────────────────────────────────────────────────────

/** The organ/service error code (`reuniao_ja_aberta`, `grupo_obrigatorio`, ...) or null. */
export function meetingErrorCode(e: unknown): string | null {
  if (!(e instanceof ApiError)) return null;
  const body = e.body as { code?: unknown; detail?: { code?: unknown } } | undefined;
  const code = body?.code ?? body?.detail?.code;
  return typeof code === "string" ? code : null;
}

// ─── Query keys ─────────────────────────────────────────────────────────────

export const meetingKeys = {
  all: ["meta-meeting"] as const,
  config: () => ["meta-meeting", "config"] as const,
  briefs: () => ["meta-meeting", "brief"] as const,
  brief: (weekStart: string) => ["meta-meeting", "brief", weekStart] as const,
  lists: () => ["meta-meeting", "list"] as const,
  details: () => ["meta-meeting", "detail"] as const,
  detail: (id: string) => ["meta-meeting", "detail", id] as const,
};

const BASE = "/api/meta/ads/meetings";

// ─── Reads ──────────────────────────────────────────────────────────────────

export function useMeetingConfig() {
  return useQuery<MeetingConfig>({
    queryKey: meetingKeys.config(),
    queryFn: () => api.get<MeetingConfig>(`${BASE}/config`),
  });
}

/**
 * The week's brief. Two signals off `data`:
 * `showSkeleton` (nothing to show yet, or only another week's numbers held as
 * placeholder — never present week A's figures under week B's header) and
 * `isRefreshing` (same week, background refetch: an indicator, never a blank).
 */
export function useMeetingBrief(weekStart: string | null) {
  const query = useQuery<MeetingBrief>({
    queryKey: meetingKeys.brief(weekStart ?? ""),
    queryFn: () => api.get<MeetingBrief>(`${BASE}/brief?week_start=${weekStart}`),
    enabled: !!weekStart,
    placeholderData: keepPreviousData,
  });
  const showSkeleton = (query.isPending && !query.data) || query.isPlaceholderData;
  const isRefreshing = query.isFetching && !!query.data && !query.isPlaceholderData;
  return { ...query, showSkeleton, isRefreshing };
}

/** The opened meeting's detail: its decisions + One's per-property quality verdicts. */
export function useMeetingDetail(meetingId: string | null | undefined) {
  const query = useQuery<MeetingDetail>({
    queryKey: meetingKeys.detail(meetingId ?? ""),
    queryFn: () => api.get<MeetingDetail>(`${BASE}/${meetingId}`),
    enabled: !!meetingId,
  });
  const showSkeleton = query.isPending && !query.data && !!meetingId;
  return { ...query, showSkeleton };
}

// ─── Cache-write helpers (pure) ─────────────────────────────────────────────

function summarize(items: DecisionItem[], base: DecisionsSection): DecisionsSection {
  return {
    ...base,
    items,
    open: items.filter((i) => i.status === "open").length,
    overdue: items.filter((i) => i.overdue).map((i) => i.id),
    due_for_review: items.filter((i) => i.due_for_review).map((i) => i.id),
  };
}

function mapBriefItems(
  old: MeetingBrief | undefined,
  fn: (items: DecisionItem[]) => DecisionItem[] | undefined,
): MeetingBrief | undefined {
  if (!old?.decisions) return old;
  const next = fn(old.decisions.items);
  return next === undefined ? old : { ...old, decisions: summarize(next, old.decisions) };
}

function mapDetailItems(
  old: MeetingDetail | undefined,
  fn: (items: DecisionItem[]) => DecisionItem[] | undefined,
): MeetingDetail | undefined {
  if (!old?.decisions) return old;
  const next = fn(old.decisions);
  return next === undefined ? old : { ...old, decisions: next };
}

/** A decision "as the user expects it to look" the moment the outcome is marked (the server adds the grade). */
function withOutcome(item: DecisionItem, outcome: Outcome): DecisionItem {
  return { ...item, status: outcome, overdue: false, due_for_review: false, follow_up_flagged: false };
}

// ─── Writes ─────────────────────────────────────────────────────────────────

/** Open the week's meeting: freezes the brief, grades due decisions, flags overdue ones (409 after the first). */
export function useOpenMeeting() {
  return useCacheWriteMutation<OpenMeetingResult, { weekStart: string }>({
    mutationFn: ({ weekStart }) => api.post<OpenMeetingResult>(BASE, { week_start: weekStart }),
    targets: ({ weekStart }) => [
      {
        // The server decides the id and the housekeeping (grades): commit the meeting ref, settle refetches the grades.
        queryKey: meetingKeys.brief(weekStart),
        commit: (old: MeetingBrief | undefined, saved) =>
          old
            ? {
                ...old,
                meeting: {
                  id: saved.meeting.id,
                  week_start: saved.meeting.week_start,
                  captured_at: saved.meeting.held_at,
                  snapshot: true,
                  status: "aberta",
                  closed_at: null,
                  closed_by: null,
                },
              }
            : old,
      },
      {
        queryKey: meetingKeys.lists(),
        match: "prefix",
        commit: (old: { data: MeetingListEntry[] } | undefined, saved) =>
          listOps.within(old, "data", (l: MeetingListEntry[]) =>
            listOps.prepend(l, {
              id: saved.meeting.id,
              week_start: saved.meeting.week_start,
              week_end: saved.meeting.week_end,
              captured_at: saved.meeting.held_at,
              config_version: saved.meeting.config_version,
              config_fingerprint: saved.meeting.config_fingerprint,
            }),
          ),
      },
    ],
  });
}

function lifecycleTargets(meetingId: string) {
  const put = (state: MeetingState) => ({
    // Every brief that carries this meeting (any week) and its detail learn the new state at once.
    briefs: (old: MeetingBrief | undefined) =>
      old?.meeting && old.meeting.id === meetingId ? { ...old, meeting: { ...old.meeting, ...state } } : old,
    detail: (old: MeetingDetail | undefined) => (old ? { ...old, meeting: { ...old.meeting, ...state } } : old),
  });
  return [
    {
      queryKey: meetingKeys.briefs(),
      match: "prefix" as const,
      commit: (old: MeetingBrief | undefined, saved: MeetingLifecycleSaved) => put(saved).briefs(old),
    },
    {
      queryKey: meetingKeys.detail(meetingId),
      commit: (old: MeetingDetail | undefined, saved: MeetingLifecycleSaved) => put(saved).detail(old),
    },
  ];
}

interface MeetingLifecycleSaved extends MeetingState {
  id: string;
}

/** Close the meeting: the server records who/when; new decisions and feedback are then refused (409 `reuniao_encerrada`). */
export function useCloseMeeting() {
  return useCacheWriteMutation<MeetingLifecycleSaved, { meetingId: string }>({
    mutationFn: ({ meetingId }) => api.post<MeetingLifecycleSaved>(`${BASE}/${meetingId}/close`),
    targets: ({ meetingId }) => lifecycleTargets(meetingId),
  });
}

/** Reopen a closed meeting (closed by mistake). Both the close and the reopen stay in the server's history. */
export function useReopenMeeting() {
  return useCacheWriteMutation<MeetingLifecycleSaved, { meetingId: string }>({
    mutationFn: ({ meetingId }) => api.post<MeetingLifecycleSaved>(`${BASE}/${meetingId}/reopen`),
    targets: ({ meetingId }) => lifecycleTargets(meetingId),
  });
}

/** Register a decision. The trigger snapshot is captured SERVER-SIDE: the item the server returns is what the cache holds. */
export function useRecordDecision() {
  return useCacheWriteMutation<DecisionItem, { meetingId: string; body: DecisionInput }>({
    mutationFn: ({ meetingId, body }) => api.post<DecisionItem>(`${BASE}/${meetingId}/decisions`, body),
    targets: ({ meetingId }) => [
      {
        // Every brief carries the lookback decisions section, so the new item belongs in all of them.
        queryKey: meetingKeys.briefs(),
        match: "prefix",
        commit: (old: MeetingBrief | undefined, saved) =>
          mapBriefItems(old, (items) => listOps.replace(items, saved.id, saved, "prepend")),
      },
      {
        queryKey: meetingKeys.detail(meetingId),
        commit: (old: MeetingDetail | undefined, saved) =>
          mapDetailItems(old, (items) => listOps.replace(items, saved.id, saved, "prepend")),
      },
    ],
  });
}

/** Mark a decision done / not done / cancelled (once). Optimistic status, then the server's graded item. */
export function useDecisionOutcome() {
  return useCacheWriteMutation<DecisionItem, { decisionId: string; outcome: Outcome; note?: string }>({
    mutationFn: ({ decisionId, outcome, note }) =>
      api.post<DecisionItem>(`${BASE}/decisions/${decisionId}/outcome`, note ? { outcome, note } : { outcome }),
    targets: ({ decisionId, outcome }) => [
      {
        queryKey: meetingKeys.briefs(),
        match: "prefix",
        optimistic: (old: MeetingBrief | undefined) =>
          mapBriefItems(old, (items) =>
            items.some((i) => i.id === decisionId)
              ? items.map((i) => (i.id === decisionId ? withOutcome(i, outcome) : i))
              : undefined,
          ),
        commit: (old: MeetingBrief | undefined, saved) =>
          mapBriefItems(old, (items) => items.map((i) => (i.id === saved.id ? saved : i))),
      },
      {
        queryKey: meetingKeys.details(),
        match: "prefix",
        optimistic: (old: MeetingDetail | undefined) =>
          mapDetailItems(old, (items) =>
            items.some((i) => i.id === decisionId)
              ? items.map((i) => (i.id === decisionId ? withOutcome(i, outcome) : i))
              : undefined,
          ),
        commit: (old: MeetingDetail | undefined, saved) =>
          mapDetailItems(old, (items) => items.map((i) => (i.id === saved.id ? saved : i))),
      },
    ],
  });
}

interface FeedbackSaved {
  session_id: string;
  week_start: string;
  imovel_code: string;
  quality: Quality;
  reason: string;
  supersedes_id: string | null;
}

/** One's quality verdict for a property (enum only, append-only; a repeat supersedes). */
export function useRecordFeedback() {
  return useCacheWriteMutation<
    FeedbackSaved,
    { meetingId: string; property_code: string; quality: Quality; reason: string }
  >({
    mutationFn: ({ meetingId, ...body }) => api.post<FeedbackSaved>(`${BASE}/${meetingId}/feedback`, body),
    targets: ({ meetingId, property_code, quality, reason }) => {
      const put = (old: MeetingDetail | undefined, id: string | null): MeetingDetail | undefined =>
        old
          ? {
              ...old,
              feedback: {
                ...old.feedback,
                [property_code]: { id, quality, reason, created_at: old.feedback?.[property_code]?.created_at ?? null },
              },
            }
          : old;
      return [
        {
          queryKey: meetingKeys.detail(meetingId),
          optimistic: (old: MeetingDetail | undefined) => put(old, null),
          // The response carries no row id: keep the verdict, settle refetches the real row.
          commit: (old: MeetingDetail | undefined) => put(old, old?.feedback?.[property_code]?.id ?? null),
        },
      ];
    },
  });
}

// ─── Text exports (Senseys gets these, never the page) ──────────────────────

/** Fetch a text/plain export. Throws ApiError on a refusal so callers can say so. */
export async function fetchMeetingText(path: string): Promise<string> {
  const blob = await api.download(`${BASE}${path}`);
  return blob.text();
}

export const agendaPath = (weekStart: string) => `/agenda.txt?week_start=${weekStart}`;
export const recapPath = (meetingId: string) => `/${meetingId}/recap.txt`;

/** Save text as a `.txt` download. */
export function saveText(text: string, filename: string): void {
  const href = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = href;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(href);
}
