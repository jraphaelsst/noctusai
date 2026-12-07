/**
 * AdsSemana — the weekly One x Senseys meeting tab. Real hooks over a mocked
 * api edge: skeleton while loading (no invented numbers), the brief's own
 * numbers, "—" + reason for a null frequency, agenda draft, opening the
 * meeting, registering a decision (and its refusal staying inline), marking an
 * outcome, and the access refusal.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, within, cleanup } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ApiError } from "@noctusai/lib";

const { mockGet, mockPost, mockDownload } = vi.hoisted(() => ({ mockGet: vi.fn(), mockPost: vi.fn(), mockDownload: vi.fn() }));
vi.mock("@noctusai/seed/infra", () => ({
  api: { get: mockGet, post: mockPost, download: mockDownload },
  supabase: {},
}));
vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

import AdsSemana from "./AdsSemana";
import type { DecisionItem, MeetingBrief } from "@/hooks/useMetaMeeting";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const OPEN = { status: "aberta", closed_at: null, closed_by: null } as const;

const DEC: DecisionItem = {
  id: "d1",
  session_id: "m1",
  kind: "trocar_criativo",
  reason_code: "frequencia",
  text: "Entrar criativo novo",
  owner_party: "senseys",
  owner_role: null,
  due_on: "2026-12-05",
  review_on: "2026-12-12",
  status: "open",
  created_at: "2026-12-01T10:00:00Z",
  subjects: [{ kind: "imovel", ref: "ONE10341" }],
  trigger: { metric: "frequency_period", value: 2.1, window: "2026-11-20..2026-11-26", source: "brief", captured_at: null, definition_version: 1 },
  overdue: true,
  follow_up_flagged: false,
  due_for_review: false,
  grade: null,
  grade_preview: null,
};

function prop(over: Record<string, unknown> = {}) {
  return {
    property_code: "ONE10341",
    key_source: "roster",
    key_flags: [],
    group: { campaign_id: "c1", campaign_name: "Camp", adset_id: "a1", adset_name: "Grupo A", properties_in_group: 2 },
    days_in_group: 16,
    group_spend_cents: 200000,
    group_spend_share_pct: 62.5,
    week: { spend_cents: 125000, leads: 40, cpl_cents: 3125, link_ctr_pct: 2.71, hook_rate_pct: 18.4, days_with_data: 7 },
    frequency_period: 2.15,
    frequency: { value: 2.15, basis: "worst_ad", reason: null, partial_window: false },
    guard: { no_chance_yet: false },
    alerts: [
      { code: "rotation_frequency", severity: "red", numbers: { frequency_period: 2.15, warn: 1.8, red: 2, basis: "worst_ad" } },
      { code: "days_in_group", severity: "warn", numbers: { days_in_group: 16, warn_days: 14 } },
    ],
    ...over,
  };
}

function brief(over: Partial<MeetingBrief> = {}): MeetingBrief {
  const noFreq = prop({
    property_code: "ONE8874",
    group: { campaign_id: "c1", campaign_name: "Camp", adset_id: "a2", adset_name: "Grupo B", properties_in_group: 1 },
    week: { spend_cents: 30000, leads: 0, cpl_cents: null, link_ctr_pct: null, hook_rate_pct: null, days_with_data: 4 },
    frequency_period: null,
    frequency: { value: null, basis: null, reason: "period_reach_not_loaded", partial_window: false },
    days_in_group: 3,
    alerts: [],
  });
  return {
    schema: "noctus.meta-ads-meeting-brief/v1",
    week: { start: "2026-11-27", end: "2026-12-03", days: 7, timezone: "America/Sao_Paulo", timezone_source: "account" },
    config: { version: 0, fingerprint: "f", thresholds: { week_start_weekday: 4 } as never },
    source: { live_graph: false, generated_at: "2026-12-03T09:00:00Z" },
    coverage: { status: "complete" },
    totals: { spend_cents: 158000, attributed_spend_cents: 155000, unattributed_spend_cents: 3000, leads: 40, leads_spend_cents: 125000, cpl_cents: 3125 },
    properties: [prop() as never, noFreq as never],
    other_objectives: [],
    unattributed: { spend_cents: 3000, ads: [{ ad_id: "x", ad_name: null, spend_cents: 3000 }] },
    previous_week_start: null,
    alerts_summary: { by_code: {}, properties_with_alert: 1 },
    meeting: null,
    decisions: { as_of: "2026-12-03", open: 1, overdue: ["d1"], due_for_review: [], items: [DEC] },
    ...over,
  };
}

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AdsSemana />
    </QueryClientProvider>,
  );
}

/** The fake server's state: a write the test answers must also change what the next read returns. */
const server: { brief: MeetingBrief; feedback: Record<string, unknown> } = { brief: brief(), feedback: {} };

function route(handlers: { brief?: () => unknown } = {}) {
  server.brief = brief();
  server.feedback = {};
  mockGet.mockImplementation((path: string) => {
    if (path.endsWith("/config")) return Promise.resolve({ version: 0, fingerprint: "f", thresholds: { week_start_weekday: 4 } });
    if (path.includes("/brief")) return handlers.brief ? (handlers.brief() as Promise<unknown>) : Promise.resolve(server.brief);
    if (/\/meetings\/[^/?]+$/.test(path))
      return Promise.resolve({ meeting: {}, decisions: server.brief.decisions.items, feedback: server.feedback });
    return Promise.reject(new Error(`unexpected GET ${path}`));
  });
}

function withDecisions(items: DecisionItem[]): MeetingBrief {
  return { ...server.brief, decisions: { ...server.brief.decisions, items, open: items.filter((i) => i.status === "open").length } };
}

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  // "Today" = Thursday 2026-12-03: the week shown is Fri 27/11 to Thu 03/12.
  vi.useFakeTimers({ toFake: ["Date"], now: new Date(2026, 11, 3, 12) });
});

describe("AdsSemana", () => {
  it("shows skeletons, never numbers, while the brief loads", () => {
    route({ brief: () => new Promise(() => {}) });
    renderPage();
    expect(screen.getByLabelText("Carregando imóveis")).toBeTruthy();
    expect(screen.getByLabelText("Carregando alertas")).toBeTruthy();
    expect(screen.queryByText(/R\$/)).toBeNull();
  });

  it("renders the server's numbers, the alert's numbers and frequency '—' with its reason", async () => {
    route();
    renderPage();
    expect(await screen.findByText("R$ 1.580,00")).toBeTruthy();
    expect(screen.getByText(/Frequência do período 2,15 \(atenção a partir de 1,8, crítico a partir de 2,0\)/)).toBeTruthy();
    const row = screen.getByRole("row", { name: /ONE8874/ });
    expect(within(row).getByText("alcance do período ainda não carregado")).toBeTruthy();
    expect(within(row).getByText("sem lead")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: /Semana de 27\/11 a 03\/12\/2026/ })).toBeTruthy();
  });

  it("filters to properties with an alert and sorts by a column", async () => {
    route();
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.click(screen.getByRole("button", { name: /Com alerta/ }));
    const table = () => within(screen.getByRole("table", { name: /Imóveis da semana/ }));
    expect(table().getByRole("row", { name: /ONE10341/ })).toBeTruthy();
    expect(table().queryByRole("row", { name: /ONE8874/ })).toBeNull();
    await user.click(screen.getByRole("button", { name: /Sem lead/ }));
    expect(table().queryByRole("row", { name: /ONE10341/ })).toBeNull();
    await user.click(screen.getByRole("button", { name: /Todos/ }));
    await user.click(screen.getByRole("button", { name: "Imóvel" }));
    expect(screen.getByRole("columnheader", { name: "Imóvel" }).getAttribute("aria-sort")).toBe("ascending");
  });

  it("takes an alert to the agenda and says the draft only lives in this browser", async () => {
    route();
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.click(screen.getByRole("button", { name: /Levar à pauta: Frequência alta/ }));
    expect(screen.getByText("Qual criativo novo entra no lugar do atual em ONE10341?")).toBeTruthy();
    expect(screen.getByText("rascunho salvo só neste navegador")).toBeTruthy();
  });

  it("opens the meeting: the page reflects it at once and the decision form appears", async () => {
    route();
    mockPost.mockImplementation(async () => {
      // The server now holds the meeting: the settle refetch must agree with the cache write.
      server.brief = { ...server.brief, meeting: { id: "m1", week_start: "2026-11-27", captured_at: "2026-12-03T14:00:00Z", snapshot: true, ...OPEN } };
      return {
        meeting: { id: "m1", week_start: "2026-11-27", week_end: "2026-12-03", held_at: "2026-12-03T14:00:00Z", config_version: 0, config_fingerprint: "f" },
        housekeeping: { graded: [], flagged_overdue: [] },
      };
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    expect(screen.queryByRole("button", { name: "Registrar decisão" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Abrir reunião" }));
    expect(await screen.findByText("Reunião aberta")).toBeTruthy();
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings", { week_start: "2026-11-27" });
    expect(await screen.findByRole("button", { name: "Registrar decisão" })).toBeTruthy();
  });

  function opened() {
    route();
    server.brief = { ...server.brief, meeting: { id: "m1", week_start: "2026-11-27", captured_at: "2026-12-03T14:00:00Z", snapshot: true, ...OPEN } };
  }

  const CLOSED = { status: "encerrada", closed_at: "2026-12-03T18:30:00Z", closed_by: "u1" } as const;

  it("closes the meeting after a confirm dialog and the page locks decisions and verdicts at once", async () => {
    opened();
    mockPost.mockImplementation(async () => {
      server.brief = { ...server.brief, meeting: { ...server.brief.meeting!, ...CLOSED } };
      return { id: "m1", ...CLOSED };
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    expect(screen.getByRole("button", { name: "Registrar decisão" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Encerrar reunião" }));
    const dialog = await screen.findByRole("dialog");
    expect(mockPost).not.toHaveBeenCalled(); // nothing is written before the confirm
    await user.click(within(dialog).getByRole("button", { name: "Encerrar reunião" }));
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings/m1/close");
    expect(await screen.findByText(/Reunião encerrada em/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Reabrir reunião" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Registrar decisão" })).toBeNull();
    expect(screen.getByText(/Reunião encerrada: não dá para registrar novas decisões/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Avaliar a qualidade dos leads/ })).toBeNull();
    // Grading earlier decisions stays possible.
    expect(screen.getByRole("button", { name: "Feita" })).toBeTruthy();
  });

  it("reopens a closed meeting and the controls come back", async () => {
    route();
    server.brief = { ...server.brief, meeting: { id: "m1", week_start: "2026-11-27", captured_at: "2026-12-03T14:00:00Z", snapshot: true, ...CLOSED } };
    mockPost.mockImplementation(async () => {
      server.brief = { ...server.brief, meeting: { ...server.brief.meeting!, ...OPEN } };
      return { id: "m1", ...OPEN };
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText(/Reunião encerrada em/);
    expect(screen.queryByRole("button", { name: "Encerrar reunião" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Reabrir reunião" }));
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings/m1/reopen");
    expect(await screen.findByText("Reunião aberta")).toBeTruthy();
    expect(await screen.findByRole("button", { name: "Registrar decisão" })).toBeTruthy();
  });

  it("says so when the server refuses to close (already closed elsewhere)", async () => {
    opened();
    const { toast } = await import("sonner");
    mockPost.mockRejectedValue(new ApiError(409, "já", { code: "reuniao_ja_encerrada" }));
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.click(screen.getByRole("button", { name: "Encerrar reunião" }));
    await user.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Encerrar reunião" }));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith("A reunião já estava encerrada. Atualizei a tela."));
  });

  it("registers a decision without ever sending a metric value, and it shows in the table", async () => {
    opened();
    const saved: DecisionItem = { ...DEC, id: "d2", kind: "pausar", reason_code: "custo", text: null, overdue: false, subjects: [{ kind: "imovel", ref: "ONE8874" }] };
    mockPost.mockImplementation(async () => {
      server.brief = withDecisions([saved, ...server.brief.decisions.items]);
      return saved;
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.selectOptions(screen.getByLabelText("Decisão"), "pausar");
    await user.selectOptions(screen.getByLabelText("Motivo"), "custo");
    await user.selectOptions(screen.getByLabelText("Imóvel"), "ONE8874");
    expect(screen.getByText("não registrada")).toBeTruthy();
    await user.click(screen.getAllByRole("button", { name: "Registrar decisão" })[0]);
    await waitFor(() => expect(mockPost).toHaveBeenCalled());
    const [path, body] = mockPost.mock.calls[0];
    expect(path).toBe("/api/meta/ads/meetings/m1/decisions");
    expect(body).toEqual({ kind: "pausar", reason_code: "custo", owner_party: "senseys", due_on: "2026-12-10", property_code: "ONE8874" });
    expect(await screen.findByText(/Pausar · ONE8874/)).toBeTruthy();
  });

  it("keeps what was typed and says why when the server refuses the decision", async () => {
    opened();
    mockPost.mockRejectedValue(new ApiError(422, "sem número", { code: "gatilho_indisponivel" }));
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.selectOptions(screen.getByLabelText("Decisão"), "mudar_verba");
    await user.selectOptions(screen.getByLabelText("Motivo"), "custo");
    await user.type(screen.getByLabelText(/Detalhe/), "Reforçar a verba");
    await user.click(screen.getAllByRole("button", { name: "Registrar decisão" })[0]);
    expect(await screen.findByText(/Não há número guardado para este motivo/)).toBeTruthy();
    expect((screen.getByLabelText(/Detalhe/) as HTMLTextAreaElement).value).toBe("Reforçar a verba");
  });

  it("asks for the group when the property sits in several", async () => {
    const multi = brief({
      meeting: { id: "m1", week_start: "2026-11-27", captured_at: null, snapshot: true, ...OPEN },
      properties: [
        prop() as never,
        prop({ group: { campaign_id: "c1", campaign_name: "Camp", adset_id: "a9", adset_name: "Grupo Z", properties_in_group: 2 } }) as never,
      ],
    });
    route({ brief: () => Promise.resolve(multi) });
    const user = userEvent.setup();
    renderPage();
    await screen.findAllByText("ONE10341");
    await user.selectOptions(screen.getByLabelText("Decisão"), "mover_grupo");
    await user.selectOptions(screen.getByLabelText("Motivo"), "frequencia");
    await user.selectOptions(screen.getByLabelText("Imóvel"), "ONE10341");
    await user.click(screen.getAllByRole("button", { name: "Registrar decisão" })[0]);
    expect(await screen.findByText(/mais de um grupo/)).toBeTruthy();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("marks an open decision as done and shows the new status at once", async () => {
    opened();
    const done: DecisionItem = { ...DEC, status: "done", overdue: false, grade_preview: { grade: "improved", delta: -0.4, delta_pct: -19, after_value: 1.7, after_window: "7d", reason: null } };
    mockPost.mockImplementation(async () => {
      server.brief = withDecisions([done]);
      return done;
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.click(screen.getByRole("button", { name: "Feita" }));
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings/decisions/d1/outcome", { outcome: "done" });
    expect(await screen.findByText("Melhorou (prévia)")).toBeTruthy();
  });

  it("registers One's quality verdict for a property with leads", async () => {
    opened();
    mockPost.mockImplementation(async () => {
      server.feedback = { ONE10341: { id: "f1", quality: "bom", reason: "agendou_visita", created_at: "2026-12-03T15:00:00Z" } };
      return { session_id: "m1", week_start: "2026-11-27", imovel_code: "ONE10341", quality: "bom", reason: "agendou_visita", supersedes_id: null };
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    expect(screen.getByText("sem leads na semana")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: /Avaliar a qualidade dos leads de ONE10341/ }));
    const dialog = await screen.findByRole("dialog");
    await user.selectOptions(within(dialog).getByLabelText("Qualidade"), "bom");
    await user.selectOptions(within(dialog).getByLabelText("Motivo"), "agendou_visita");
    await user.click(within(dialog).getByRole("button", { name: "Registrar avaliação" }));
    expect(mockPost).toHaveBeenCalledWith("/api/meta/ads/meetings/m1/feedback", { property_code: "ONE10341", quality: "bom", reason: "agendou_visita" });
    expect(await screen.findByText("Agendou visita")).toBeTruthy();
  });

  it("downloads the agenda text, and says so when the server refuses", async () => {
    route();
    mockDownload.mockRejectedValueOnce(new ApiError(500, "falhou"));
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    await user.click(screen.getByRole("button", { name: /Baixar pauta/ }));
    expect((await screen.findByRole("alert")).textContent).toContain("Não foi possível baixar a pauta");
    expect(mockDownload).toHaveBeenCalledWith("/api/meta/ads/meetings/agenda.txt?week_start=2026-11-27");
  });

  it("the recap button needs an open meeting", async () => {
    route();
    renderPage();
    await screen.findByText("R$ 1.580,00");
    expect(screen.getByRole("button", { name: /Copiar resumo/ })).toHaveProperty("disabled", true);
  });

  it("an admin-only refusal says so instead of showing an empty week", async () => {
    route({ brief: () => Promise.reject(new ApiError(403, "Forbidden")) });
    renderPage();
    expect(await screen.findByText("Sem acesso à reunião semanal")).toBeTruthy();
  });
});
