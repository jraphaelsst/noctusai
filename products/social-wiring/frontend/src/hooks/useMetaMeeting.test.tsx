/**
 * useMetaMeeting — week math, the loading signals and the cache writes of the
 * weekly-meeting hooks. Cache assertions are made WHILE the request is in
 * flight (a deferred promise): the screen must already say what the user did.
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor, act } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { ApiError } from "@noctusai/lib";

const { mockGet, mockPost, mockDownload } = vi.hoisted(() => ({ mockGet: vi.fn(), mockPost: vi.fn(), mockDownload: vi.fn() }));
vi.mock("@noctusai/seed/infra", () => ({
  api: { get: mockGet, post: mockPost, download: mockDownload },
  supabase: {},
}));

import {
  addDays,
  fetchMeetingText,
  isFutureWeek,
  meetingErrorCode,
  meetingKeys,
  useDecisionOutcome,
  useMeetingBrief,
  useOpenMeeting,
  useRecordDecision,
  useRecordFeedback,
  weekStartContaining,
  type DecisionItem,
  type MeetingBrief,
  type MeetingDetail,
} from "./useMetaMeeting";

function decision(over: Partial<DecisionItem> = {}): DecisionItem {
  return {
    id: "d1",
    session_id: "m1",
    kind: "trocar_criativo",
    reason_code: "frequencia",
    text: null,
    owner_party: "senseys",
    owner_role: null,
    due_on: "2026-12-10",
    review_on: "2026-12-17",
    status: "open",
    created_at: "2026-12-04T15:00:00Z",
    subjects: [{ kind: "imovel", ref: "ONE10341" }],
    trigger: null,
    overdue: true,
    follow_up_flagged: false,
    due_for_review: false,
    grade: null,
    grade_preview: null,
    ...over,
  };
}

function brief(items: DecisionItem[] = [decision()]): MeetingBrief {
  return {
    schema: "noctus.meta-ads-meeting-brief/v1",
    week: { start: "2026-11-27", end: "2026-12-03", days: 7, timezone: "America/Sao_Paulo", timezone_source: "account" },
    config: { version: 0, fingerprint: "x", thresholds: {} as never },
    source: { live_graph: false, generated_at: "2026-12-03T10:00:00Z" },
    coverage: { status: "complete" },
    totals: { spend_cents: 0, attributed_spend_cents: 0, unattributed_spend_cents: 0, leads: 0, leads_spend_cents: 0, cpl_cents: null },
    properties: [],
    other_objectives: [],
    unattributed: { spend_cents: 0, ads: [] },
    previous_week_start: null,
    alerts_summary: { by_code: {}, properties_with_alert: 0 },
    meeting: null,
    decisions: { as_of: "2026-12-03", open: items.filter((i) => i.status === "open").length, overdue: [], due_for_review: [], items },
  };
}

function setup() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
  return { qc, wrapper };
}

function deferred<T>() {
  let resolve!: (v: T) => void;
  let reject!: (e: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("week math (Friday to Thursday)", () => {
  it("finds the Friday that starts the week containing a day", () => {
    expect(weekStartContaining(new Date(2026, 11, 3))).toBe("2026-11-27"); // Thursday
    expect(weekStartContaining(new Date(2026, 11, 4))).toBe("2026-12-04"); // Friday itself
    expect(weekStartContaining(new Date(2026, 11, 6))).toBe("2026-12-04"); // Sunday
  });

  it("honours a configured week start weekday (Monday = 0)", () => {
    expect(weekStartContaining(new Date(2026, 11, 3), 0)).toBe("2026-11-30");
  });

  it("adds days across month and year ends and flags a future week", () => {
    expect(addDays("2026-12-28", 7)).toBe("2027-01-04");
    expect(isFutureWeek("2026-12-04", new Date(2026, 11, 3))).toBe(true);
    expect(isFutureWeek("2026-11-27", new Date(2026, 11, 3))).toBe(false);
  });

  it("reads the organ error code from either body shape", () => {
    expect(meetingErrorCode(new ApiError(409, "x", { code: "reuniao_ja_aberta" }))).toBe("reuniao_ja_aberta");
    expect(meetingErrorCode(new ApiError(422, "x", { detail: { code: "grupo_obrigatorio" } }))).toBe("grupo_obrigatorio");
    expect(meetingErrorCode(new Error("x"))).toBeNull();
  });
});

describe("useMeetingBrief loading signals", () => {
  it("is a skeleton until the first answer, then shows data", async () => {
    const d = deferred<MeetingBrief>();
    mockGet.mockReturnValue(d.promise);
    const { wrapper } = setup();
    const { result } = renderHook(() => useMeetingBrief("2026-11-27"), { wrapper });
    expect(result.current.showSkeleton).toBe(true);
    expect(result.current.data).toBeUndefined();
    await act(async () => d.resolve(brief()));
    await waitFor(() => expect(result.current.showSkeleton).toBe(false));
    expect(mockGet).toHaveBeenCalledWith("/api/meta/ads/meetings/brief?week_start=2026-11-27");
  });

  it("never shows another week's numbers under a new week (placeholder = skeleton)", async () => {
    mockGet.mockResolvedValueOnce(brief());
    const { wrapper } = setup();
    const { result, rerender } = renderHook(({ w }) => useMeetingBrief(w), { initialProps: { w: "2026-11-27" }, wrapper });
    await waitFor(() => expect(result.current.showSkeleton).toBe(false));
    const next = deferred<MeetingBrief>();
    mockGet.mockReturnValueOnce(next.promise);
    rerender({ w: "2026-11-20" });
    expect(result.current.showSkeleton).toBe(true);
    expect(result.current.isRefreshing).toBe(false);
    await act(async () => next.resolve(brief()));
    await waitFor(() => expect(result.current.showSkeleton).toBe(false));
  });

  it("a background refetch of the same week is an indicator, not a skeleton", async () => {
    mockGet.mockResolvedValueOnce(brief());
    const { wrapper, qc } = setup();
    const { result } = renderHook(() => useMeetingBrief("2026-11-27"), { wrapper });
    await waitFor(() => expect(result.current.showSkeleton).toBe(false));
    const again = deferred<MeetingBrief>();
    mockGet.mockReturnValueOnce(again.promise);
    act(() => {
      void qc.invalidateQueries({ queryKey: meetingKeys.brief("2026-11-27") });
    });
    await waitFor(() => expect(result.current.isRefreshing).toBe(true));
    expect(result.current.showSkeleton).toBe(false);
    expect(result.current.data).toBeDefined();
    await act(async () => again.resolve(brief()));
  });
});

describe("cache writes", () => {
  it("opening a meeting puts the meeting ref in the week's brief at once", async () => {
    const { wrapper, qc } = setup();
    qc.setQueryData(meetingKeys.brief("2026-11-27"), brief());
    const d = deferred<unknown>();
    mockPost.mockReturnValue(d.promise);
    const { result } = renderHook(() => useOpenMeeting(), { wrapper });
    act(() => result.current.mutate({ weekStart: "2026-11-27" }));
    await act(async () =>
      d.resolve({
        meeting: { id: "m1", week_start: "2026-11-27", week_end: "2026-12-03", held_at: "2026-12-03T14:00:00Z", config_version: 0, config_fingerprint: "x" },
        housekeeping: { graded: [], flagged_overdue: [] },
      }),
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings", { week_start: "2026-11-27" });
    expect(qc.getQueryData<MeetingBrief>(meetingKeys.brief("2026-11-27"))?.meeting).toEqual({
      id: "m1",
      week_start: "2026-11-27",
      captured_at: "2026-12-03T14:00:00Z",
      snapshot: true,
      // A just-opened meeting is open: the lifecycle fields say so (close/reopen, 2026-12-06).
      status: "aberta",
      closed_at: null,
      closed_by: null,
    });
  });

  it("a registered decision lands in every cached brief and the meeting detail with the server's trigger", async () => {
    const { wrapper, qc } = setup();
    qc.setQueryData(meetingKeys.brief("2026-11-27"), brief([]));
    qc.setQueryData(meetingKeys.brief("2026-11-20"), brief([]));
    const detail: MeetingDetail = { meeting: {}, decisions: [], feedback: {} };
    qc.setQueryData(meetingKeys.detail("m1"), detail);
    const saved = decision({ id: "d9", overdue: false, trigger: { metric: "frequency_period", value: 2.1, window: "7d", source: "brief", captured_at: null, definition_version: 1 } });
    mockPost.mockResolvedValue(saved);
    const { result } = renderHook(() => useRecordDecision(), { wrapper });
    await act(async () => {
      await result.current.mutateAsync({ meetingId: "m1", body: { kind: "trocar_criativo", reason_code: "frequencia", owner_party: "senseys" } });
    });
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings/m1/decisions", {
      kind: "trocar_criativo",
      reason_code: "frequencia",
      owner_party: "senseys",
    });
    for (const w of ["2026-11-27", "2026-11-20"]) {
      const b = qc.getQueryData<MeetingBrief>(meetingKeys.brief(w))!;
      expect(b.decisions.items.map((i) => i.id)).toEqual(["d9"]);
      expect(b.decisions.open).toBe(1);
    }
    expect(qc.getQueryData<MeetingDetail>(meetingKeys.detail("m1"))!.decisions[0].trigger?.value).toBe(2.1);
  });

  it("an outcome flips the status while the request is in flight, then keeps the graded item", async () => {
    const { wrapper, qc } = setup();
    qc.setQueryData(meetingKeys.brief("2026-11-27"), brief([decision()]));
    const d = deferred<DecisionItem>();
    mockPost.mockReturnValue(d.promise);
    const { result } = renderHook(() => useDecisionOutcome(), { wrapper });
    act(() => result.current.mutate({ decisionId: "d1", outcome: "done" }));
    await waitFor(() => expect(qc.getQueryData<MeetingBrief>(meetingKeys.brief("2026-11-27"))!.decisions.items[0].status).toBe("done"));
    expect(qc.getQueryData<MeetingBrief>(meetingKeys.brief("2026-11-27"))!.decisions.open).toBe(0);
    expect(result.current.isPending).toBe(true);
    const graded = decision({ status: "done", overdue: false, grade_preview: { grade: "improved", delta: -1, delta_pct: -20, after_value: 1.6, after_window: "7d", reason: null } });
    await act(async () => d.resolve(graded));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(qc.getQueryData<MeetingBrief>(meetingKeys.brief("2026-11-27"))!.decisions.items[0].grade_preview?.grade).toBe("improved");
  });

  it("a refused outcome rolls the optimistic status back", async () => {
    const { wrapper, qc } = setup();
    qc.setQueryData(meetingKeys.brief("2026-11-27"), brief([decision()]));
    const d = deferred<DecisionItem>();
    mockPost.mockReturnValue(d.promise);
    const { result } = renderHook(() => useDecisionOutcome(), { wrapper });
    act(() => result.current.mutate({ decisionId: "d1", outcome: "cancelled" }));
    await waitFor(() => expect(qc.getQueryData<MeetingBrief>(meetingKeys.brief("2026-11-27"))!.decisions.items[0].status).toBe("cancelled"));
    await act(async () => d.reject(new ApiError(409, "Decisão já tem resultado")));
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(qc.getQueryData<MeetingBrief>(meetingKeys.brief("2026-11-27"))!.decisions.items[0].status).toBe("open");
  });

  it("a quality verdict shows in the meeting detail while saving and is sent as an enum only", async () => {
    const { wrapper, qc } = setup();
    qc.setQueryData<MeetingDetail>(meetingKeys.detail("m1"), { meeting: {}, decisions: [], feedback: {} });
    const d = deferred<unknown>();
    mockPost.mockReturnValue(d.promise);
    const { result } = renderHook(() => useRecordFeedback(), { wrapper });
    act(() => result.current.mutate({ meetingId: "m1", property_code: "ONE10341", quality: "ruim", reason: "perfil_errado" }));
    await waitFor(() => expect(qc.getQueryData<MeetingDetail>(meetingKeys.detail("m1"))!.feedback.ONE10341?.quality).toBe("ruim"));
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings/m1/feedback", {
      property_code: "ONE10341",
      quality: "ruim",
      reason: "perfil_errado",
    });
    await act(async () => d.resolve({ session_id: "m1", week_start: "2026-11-27", imovel_code: "ONE10341", quality: "ruim", reason: "perfil_errado", supersedes_id: null }));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(qc.getQueryData<MeetingDetail>(meetingKeys.detail("m1"))!.feedback.ONE10341.reason).toBe("perfil_errado");
  });
});

describe("text exports", () => {
  it("reads the plain-text endpoint through the authenticated client", async () => {
    mockDownload.mockResolvedValue(new Blob(["PAUTA\n- ONE10341"], { type: "text/plain" }));
    await expect(fetchMeetingText("/agenda.txt?week_start=2026-11-27")).resolves.toBe("PAUTA\n- ONE10341");
    expect(mockDownload).toHaveBeenCalledWith("/api/meta/ads/meetings/agenda.txt?week_start=2026-11-27");
  });
});
