/**
 * Mônica's side of the patients' app, pressed through the real routes: access, entries, reschedule requests, the
 * calendar and who may read. Only the product `api` client is replaced (contract §7, §11, §12).
 */
import * as React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { ApiError, ConfirmProvider } from "@noctusai/lib";

const state = vi.hoisted(() => ({ isAdmin: true }));
const { api } = vi.hoisted(() => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn(), upload: vi.fn(), download: vi.fn() },
}));
vi.mock("@/lib/api", () => ({ api, getAuthToken: async () => null }));
vi.mock("@noctusai/lib/design-system", async (orig) => ({ ...(await orig<object>()), useIsOrgAdmin: () => state.isAdmin }));

import Configuracoes from "../Configuracoes";
import Pacientes from "../Pacientes";

const CONFIG = {
  noun_singular: "Paciente", noun_plural: "Pacientes",
  statuses: [{ slug: "ativo", label: "Ativo", color: "success" }],
  session_statuses: [{ slug: "agendada", label: "Agendada", color: "primary", billable: false }, { slug: "realizada", label: "Realizada", color: "success", billable: true }],
  default_session_status: "agendada", default_duration_min: 50, default_price_cents: null,
  payment_methods: [], timezone: "America/Sao_Paulo", finance_enabled: true, absence_statuses: [], done_session_status: "realizada", clinical_notes: false,
};
const paciente = (over = {}) => ({
  id: "p1", name: "Bia Lima", phone: "+5511994573387", email: null, doc: null, birth_date: null, status: "ativo", tags: [], notes: null, lead_id: null,
  whatsapp_chat_id: null, default_price_cents: 20000, session_duration_min: 50, started_at: "2026-10-29", created_at: "2026-10-29T12:00:00Z", updated_at: "2026-10-29T12:00:00Z",
  summary: { next_session_at: null, last_session_at: null, sessions_done: 0, open_cents: 0, overdue_cents: 0, paid_cents: 0 }, ...over,
});
const SESSAO = {
  id: "s1", client_id: "p1", client_name: "Bia Lima", schedule_id: "sc1", starts_at: "2026-12-28T10:00:00-03:00", duration_min: 50, status: "agendada", notes: null,
  price_cents: 20000, entry_id: null, payment_status: "none", charge_status: null, settled_cents: 0, created_at: "2026-12-01T12:00:00Z", updated_at: "2026-12-01T12:00:00Z",
};
const acesso = (over = {}) => ({ state: "sem_acesso", invite_expires_at: null, linked_at: null, email: null, last_seen_at: null, claimed_email: null, claimed_at: null, ...over });
const anotacao = (over = {}) => ({
  id: "a1", status: "concluida", session_id: "s0", happened: "Discuti com minha irmã <b>ontem</b>", mind: "Que eu exagero", emotions: ["ansiedade", "nova-emocao"], did: "Fui andar",
  question_id: "q1", question_text: "O que ficou da última sessão?", answer: "O silêncio", awakened_ids: ["d1"], extra: null, bring: "sim",
  created_at: "2026-12-18T13:00:00Z", updated_at: "2026-12-18T13:00:00Z", concluded_at: "2026-12-18T13:00:00Z", edited_at: "2026-12-19T13:00:00Z", ...over,
});
const pedido = (over = {}) => ({
  id: "r1", client_id: "p1", client_name: "Bia Lima", session_id: "s1", session_starts_at: "2026-12-28T10:00:00-03:00", status: "aguardando_clinica",
  requested_starts_at: "2026-12-29T15:00:00-03:00", preference_text: null, proposed_starts_at: null, reply_text: null,
  created_at: "2026-12-22T10:00:00Z", updated_at: "2026-12-22T10:00:00Z", ...over,
});
const evento = (over = {}) => ({
  key: "k", kind: "livre", starts_at: "2026-12-28T14:00:00-03:00", duration_min: 50, recurring: true, client_id: null, client_name: null, session_id: null,
  schedule_id: null, slot_id: "f1", status: null, status_label: null, open_request_id: null, ...over,
});
const LIVRE = evento({ key: "livre:f1:2026-12-28" });
const MARCADA = evento({ key: "sessao:s1", kind: "sessao", starts_at: "2026-12-28T10:00:00-03:00", client_id: "p1", client_name: "Bia Lima", session_id: "s1", schedule_id: "sc1", slot_id: null, status: "agendada", status_label: "Agendada" });
const PREVISTA = evento({ key: "previsto:sc2:2026-12-28", kind: "previsto", starts_at: "2026-12-28T16:00:00-03:00", client_id: "p2", client_name: "Clara Reis", schedule_id: "sc2", slot_id: null });

/** What the fake server answers; a test overrides one path. */
let gets: Record<string, unknown>;
const base = (): Record<string, unknown> => ({
  "/api/clients/config": { data: CONFIG },
  "/api/clients/tags": { data: [] },
  "/api/clients": { data: [paciente(), paciente({ id: "p2", name: "Clara Reis" })], next_cursor: null },
  "/api/clients/p1": { data: paciente() },
  "/api/clients/p2": { data: paciente({ id: "p2", name: "Clara Reis", phone: null }) },
  "/api/clients/sessions": { data: [SESSAO] },
  "/api/clients/sessions/s1/events": { data: [] },
  "/api/clients/p1/sessions": { data: [] },
  "/api/clients/summary": { data: { month: "2026-12", sessions: 0, by_status: {}, billed_cents: 0, received_cents: 0, open_cents: 0 } },
  "/api/portal-admin/clients/p1/access": { data: acesso() },
  "/api/portal-admin/clients/p1/diary": { data: { entries: [anotacao()], changes: [{ kind: "apagada", entry_id: "a9", occurred_at: "2026-12-20T13:00:00Z" }] } },
  "/api/portal-admin/reschedule": { data: [] },
  "/api/portal-admin/calendar": { data: [MARCADA, LIVRE, PREVISTA] },
  "/api/portal-admin/clinicians": { data: [] },
  "/api/team": { data: [{ id: "u1", email: "monica@exemplo.com", nome: "Mônica", org_role: "owner", created_at: null }, { id: "u2", email: "rita@exemplo.com", nome: "Rita", org_role: "admin", created_at: null }] },
  "/api/whatsapp/connections": [],
});

beforeEach(() => {
  state.isAdmin = true;
  gets = base();
  api.get.mockReset().mockImplementation(async (path: string) => {
    const v = gets[path.split("?")[0]];
    if (v instanceof Error) throw v;
    if (typeof v === "function") return (v as () => unknown)();
    if (v === undefined) throw new Error(`unrouted GET ${path}`);
    return v;
  });
  for (const m of ["post", "put", "patch", "delete"] as const) api[m].mockReset().mockResolvedValue({ data: {} });
});
afterEach(cleanup);

const recusa = (status: number, code: string) => new ApiError(status, "x", { detail: { code, message: "x" } });
let qc: QueryClient;
function Where() {
  const l = useLocation();
  return <span data-testid="where">{l.pathname + l.search}</span>;
}
function abrir(path: string, routePath = "/pacientes/*", page: React.ReactElement = <Pacientes />) {
  qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ConfirmProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path={routePath} element={<>{page}<Where /></>} />
            <Route path="*" element={<Where />} />
          </Routes>
        </MemoryRouter>
      </ConfirmProvider>
    </QueryClientProvider>,
  );
}
const botao = (name: RegExp | string) => screen.findByRole("button", { name });
/** The confirm dialog's own button (the page behind it can carry the same words). */
const confirmar = async (name: string) => {
  const all = await screen.findAllByRole("button", { name });
  fireEvent.click(all[all.length - 1]);
};

describe("Acesso da paciente", () => {
  const ABA = "/pacientes/p1?aba=acesso";

  it("creates the invite, shows the link once and never keeps it in the query cache", async () => {
    api.post.mockResolvedValue({ data: { url: "https://app.exemplo/entrar#t0k3n", expires_at: "2026-12-25T13:00:00Z" } });
    abrir(ABA);
    fireEvent.click(await botao("Criar link de convite"));
    expect(await screen.findByLabelText("Link de convite")).toHaveValue("https://app.exemplo/entrar#t0k3n");
    expect(api.post).toHaveBeenCalledWith("/api/portal-admin/clients/p1/invite", {});
    expect(screen.getByText(/só aparece agora/i)).toBeInTheDocument();
    expect(screen.getByText(/72 horas/)).toBeInTheDocument();
    expect(JSON.stringify(qc.getQueryCache().getAll().map((q) => q.state.data))).not.toContain("t0k3n");
  });

  it("a pending invite can be cancelled", async () => {
    gets["/api/portal-admin/clients/p1/access"] = { data: acesso({ state: "convidada", invite_expires_at: "2026-12-25T13:00:00Z" }) };
    abrir(ABA);
    fireEvent.click(await botao("Cancelar convite"));
    await confirmar("Cancelar convite");
    await waitFor(() => expect(api.delete).toHaveBeenCalledWith("/api/portal-admin/clients/p1/invite"));
  });

  it("who used the invite must be confirmed, with the prompt; the pilot limit is explained", async () => {
    gets["/api/portal-admin/clients/p1/access"] = { data: acesso({ state: "aguardando_confirmacao", claimed_email: "bia@exemplo.com", claimed_at: "2026-12-22T13:00:00Z" }) };
    api.post.mockRejectedValue(recusa(409, "LIMITE_PILOTO"));
    abrir(ABA);
    expect(await screen.findByText(/bia@exemplo\.com/)).toBeInTheDocument();
    expect(screen.getByText(/Confirme com a paciente por outro canal que esta conta é dela/)).toBeInTheDocument();
    fireEvent.click(await botao("Confirmar conta"));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/portal-admin/clients/p1/access/confirm", {}));
    expect(await screen.findByRole("alert")).toHaveTextContent(/até 3 pacientes/);
  });

  it("rejecting asks first and posts", async () => {
    gets["/api/portal-admin/clients/p1/access"] = { data: acesso({ state: "aguardando_confirmacao", claimed_email: "x@exemplo.com", claimed_at: "2026-12-22T13:00:00Z" }) };
    abrir(ABA);
    fireEvent.click(await botao("Recusar conta"));
    expect(api.post).not.toHaveBeenCalled();
    await confirmar("Recusar conta");
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/portal-admin/clients/p1/access/reject", {}));
  });

  it("suspends an active account and shows the new state before the refetch answers", async () => {
    gets["/api/portal-admin/clients/p1/access"] = { data: acesso({ state: "ativa", email: "bia@exemplo.com", linked_at: "2026-12-20T13:00:00Z" }) };
    abrir(ABA);
    const suspender = await botao("Suspender acesso");
    gets["/api/portal-admin/clients/p1/access"] = () => new Promise(() => {}); // the refetch never answers
    fireEvent.click(suspender);
    await confirmar("Suspender acesso");
    expect(await botao("Reativar acesso")).toBeInTheDocument();
    expect(api.post).toHaveBeenCalledWith("/api/portal-admin/clients/p1/suspend", {});
  });

  it("shows that the patient asked to close the account", async () => {
    gets["/api/portal-admin/clients/p1/access"] = { data: acesso({ state: "ativa", email: "bia@exemplo.com", closure_requested_at: "2026-12-22T13:00:00Z" }) };
    abrir(ABA);
    expect(await screen.findByText(/Ela pediu para encerrar a conta em/)).toBeInTheDocument();
  });

  it("erasing needs the word typed", async () => {
    gets["/api/portal-admin/clients/p1/access"] = { data: acesso({ state: "ativa", email: "bia@exemplo.com" }) };
    abrir(ABA);
    fireEvent.click(await botao("Apagar anotações e acesso"));
    const dialogo = await screen.findByRole("dialog");
    const apagar = within(dialogo).getByRole("button", { name: "Apagar para sempre" });
    expect(apagar).toBeDisabled();
    fireEvent.change(within(dialogo).getByLabelText(/Digite APAGAR/), { target: { value: "apagar" } });
    expect(apagar).toBeEnabled();
    fireEvent.click(apagar);
    await waitFor(() => expect(api.delete).toHaveBeenCalledTimes(1));
  });

  // AC-24 (the screen half)
  it("deleting the record while she has data in the app says what comes first, and leads there", async () => {
    api.delete.mockRejectedValue(new ApiError(409, "x", { error: { code: "TEM_DADOS_NO_PORTAL", message: "texto do servidor" } }));
    abrir("/pacientes/p1?aba=dados");
    fireEvent.click(await screen.findByTestId("client-delete"));
    await confirmar("Excluir");
    const aviso = await screen.findByText(/Apagar anotações e acesso.*volte aqui/);
    expect(aviso).not.toHaveTextContent("texto do servidor");
    fireEvent.click(screen.getByRole("link", { name: /Acesso da paciente/ }));
    expect(screen.getByTestId("where")).toHaveTextContent("/pacientes/p1?aba=acesso");
    expect(await screen.findByTestId("acesso-da-paciente")).toBeInTheDocument();
  });

  it("both erase texts say the login stays and opens nothing, never that the account is erased", async () => {
    abrir(ABA);
    expect(await screen.findByText(/login dela \(e-mail e senha\) continua, mas não abre mais nada/)).toBeInTheDocument();
    fireEvent.click(await botao("Apagar anotações e acesso"));
    const dialogo = await screen.findByRole("dialog");
    expect(dialogo).toHaveTextContent(/login dela \(e-mail e senha\) continua existindo, mas não abre mais nada aqui/);
    expect(document.body).not.toHaveTextContent(/apaga[^.]*\ba conta\b/i);
  });

  // AC-23 (the screen half)
  it("support refused at the door reads why", async () => {
    api.post.mockRejectedValue(recusa(403, "QUALQUER_CODIGO"));
    abrir(ABA);
    fireEvent.click(await botao("Criar link de convite"));
    expect(await screen.findByText(/O suporte não pode fazer isto/)).toBeInTheDocument();
  });

  it("someone who is not an admin sees the state and no action", async () => {
    state.isAdmin = false;
    abrir(ABA);
    expect(await screen.findByText(/ainda não tem acesso/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Criar link de convite" })).toBeNull();
  });
});

describe("Anotações da paciente", () => {
  const ABA = "/pacientes/p1?aba=anotacoes";

  it("shows the entry as plain text, with the edited and erased marks", async () => {
    abrir(ABA);
    expect(await screen.findByText("Discuti com minha irmã <b>ontem</b>")).toBeInTheDocument();
    expect(screen.getByText("Ansiedade, nova-emocao")).toBeInTheDocument();
    expect(screen.getByText("Lembrei de uma situação que vivi.")).toBeInTheDocument();
    expect(screen.getByText(/Editada em .*19\/12/)).toBeInTheDocument();
    expect(screen.getByText(/apagada em .*20\/12/i)).toBeInTheDocument();
  });

  it("403 says who may read, never an empty list", async () => {
    gets["/api/portal-admin/clients/p1/diary"] = recusa(403, "SOMENTE_TERAPEUTA");
    abrir(ABA);
    expect(await screen.findByText(/Só quem foi autorizada pode ler/)).toBeInTheDocument();
    expect(screen.queryByText(/ainda não concluiu/)).toBeNull();
  });

  it("a failed read is an error with a retry; no entries is said in words", async () => {
    gets["/api/portal-admin/clients/p1/diary"] = new ApiError(500, "x", {});
    abrir(ABA);
    const denovo = await botao("Tentar de novo");
    gets["/api/portal-admin/clients/p1/diary"] = { data: { entries: [], changes: [] } };
    fireEvent.click(denovo);
    expect(await screen.findByText(/ainda não concluiu nenhuma anotação/)).toBeInTheDocument();
  });
});

describe("Pedidos de remarcação", () => {
  const PATH = "/pacientes/remarcacoes";

  it("what waits for the clinic comes first; confirming posts and moves it before the refetch answers", async () => {
    gets["/api/portal-admin/reschedule"] = { data: [pedido({ id: "r0", client_name: "Dora", client_id: "p2", status: "recusada" }), pedido()] };
    api.post.mockResolvedValue({ data: { id: "r1", status: "confirmada" } });
    abrir(PATH);
    const cartao = await screen.findByTestId("pedido-r1");
    expect(cartao).toHaveTextContent("Bia Lima");
    expect(cartao).toHaveTextContent("15:00");
    expect(cartao.compareDocumentPosition(screen.getByTestId("pedido-r0")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    gets["/api/portal-admin/reschedule"] = () => new Promise(() => {});
    fireEvent.click(within(cartao).getByRole("button", { name: "Confirmar" }));
    await confirmar("Confirmar horário");
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/portal-admin/reschedule/r1/confirm", {}));
    await waitFor(() => expect(screen.getByTestId("pedido-r1")).toHaveTextContent("Confirmado"));
    expect(screen.getByTestId("pedido-r1")).toHaveTextContent("Bia Lima");
  });

  it("free text asks for the hour before confirming", async () => {
    gets["/api/portal-admin/reschedule"] = { data: [pedido({ requested_starts_at: null, preference_text: "Quinta de manhã" })] };
    abrir(PATH);
    const cartao = await screen.findByTestId("pedido-r1");
    expect(cartao).toHaveTextContent("Quinta de manhã");
    fireEvent.click(within(cartao).getByRole("button", { name: "Marcar horário" }));
    fireEvent.change(await screen.findByLabelText("Dia"), { target: { value: "2026-12-31" } });
    fireEvent.change(screen.getByLabelText("Hora"), { target: { value: "09:00" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirmar horário" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/portal-admin/reschedule/r1/confirm", { starts_at: "2026-12-31T09:00:00-03:00" }));
  });

  it("an hour taken meanwhile keeps the drawer and explains; a request that changed says so on the page and reloads", async () => {
    gets["/api/portal-admin/reschedule"] = { data: [pedido()] };
    abrir(PATH);
    fireEvent.click(within(await screen.findByTestId("pedido-r1")).getByRole("button", { name: "Propor outro horário" }));
    fireEvent.change(await screen.findByLabelText("Dia"), { target: { value: "2026-12-31" } });
    fireEvent.change(screen.getByLabelText("Hora"), { target: { value: "09:00" } });
    api.post.mockRejectedValueOnce(recusa(409, "HORARIO_INDISPONIVEL"));
    fireEvent.click(screen.getByRole("button", { name: "Enviar proposta" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Esse horário já está ocupado");
    expect(screen.getByLabelText("Hora")).toHaveValue("09:00");

    gets["/api/portal-admin/reschedule"] = { data: [pedido({ status: "cancelada" })] };
    api.post.mockRejectedValueOnce(recusa(409, "ESTADO_INVALIDO"));
    fireEvent.click(screen.getByRole("button", { name: "Enviar proposta" }));
    expect(await screen.findByText(/Isto mudou enquanto você olhava/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Hora")).toBeNull();
    await waitFor(() => expect(screen.getByTestId("pedido-r1")).toHaveTextContent("Cancelado"));
  });

  it("the WhatsApp link carries a neutral text: no name, no hour, no content", async () => {
    gets["/api/portal-admin/reschedule"] = { data: [pedido({ status: "aguardando_paciente", proposed_starts_at: "2026-12-30T10:00:00-03:00", reply_text: "Pode ser?" })] };
    abrir(PATH);
    const link = await screen.findByRole("link", { name: /Avisar Bia Lima no WhatsApp/ });
    const href = decodeURIComponent(link.getAttribute("href")!);
    expect(href).toMatch(/^https:\/\/wa\.me\/5511994573387\?text=/);
    expect(href).not.toMatch(/Bia|10:00|30\/12|Pode ser/);
  });

  it("nothing pending is said in words; a failed read is not 'nothing pending'", async () => {
    const { unmount } = abrir(PATH);
    expect(await screen.findByText(/Nenhum pedido esperando você/)).toBeInTheDocument();
    unmount();
    gets["/api/portal-admin/reschedule"] = new ApiError(500, "x", {});
    abrir(PATH);
    expect(await botao("Tentar de novo")).toBeInTheDocument();
    expect(screen.queryByText(/Nenhum pedido esperando você/)).toBeNull();
  });
});

describe("Agenda", () => {
  const DIA = "/pacientes/agenda?v=dia&d=2026-12-28";
  const livre = () => screen.findByRole("button", { name: /^Horário livre: Livre/ });

  it("taken, forecast and free are told apart in words", async () => {
    abrir(DIA);
    expect(await livre()).toHaveAttribute("data-estilo", "livre");
    expect(screen.getByRole("button", { name: /^Agendada: Bia Lima/ })).toHaveAttribute("data-estilo", "marcado");
    expect(screen.getByRole("button", { name: /^Sessão prevista: Clara Reis/ })).toHaveAttribute("data-estilo", "previsto");
    expect(api.get).toHaveBeenCalledWith("/api/portal-admin/calendar", { from: "2026-12-28", to: "2026-12-28" });
  });

  it("a taken hour opens the existing session detail", async () => {
    abrir(DIA);
    fireEvent.click(await screen.findByRole("button", { name: /^Agendada: Bia Lima/ }));
    expect(await screen.findByTestId("session-detail")).toBeInTheDocument();
  });

  it("Colocar paciente fills the free hour and draws it before the refetch answers", async () => {
    api.post.mockResolvedValue({ data: { schedule_id: "sc9", session_id: null } });
    abrir(DIA);
    fireEvent.click(await livre());
    fireEvent.click(await screen.findByRole("button", { name: "Clara Reis" }));
    gets["/api/portal-admin/calendar"] = () => new Promise(() => {});
    fireEvent.click(screen.getByRole("button", { name: "Colocar paciente neste horário" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/api/portal-admin/calendar/slots/f1/fill", { client_id: "p2", mode: "semanal", date: "2026-12-28" }));
    await waitFor(() => expect(screen.getAllByRole("button", { name: /^Sessão prevista: Clara Reis/ })).toHaveLength(2));
    expect(screen.queryByRole("button", { name: /^Horário livre: Livre/ })).toBeNull();
  });

  it("two people at once: the second one is told and nothing typed is lost", async () => {
    api.post.mockRejectedValue(recusa(409, "HORARIO_OCUPADO"));
    abrir(DIA);
    fireEvent.click(await livre());
    fireEvent.click(await screen.findByRole("button", { name: "Clara Reis" }));
    fireEvent.click(screen.getByRole("button", { name: "Colocar paciente neste horário" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("já está ocupado");
    expect(screen.getByText("Clara Reis", { selector: "strong" })).toBeInTheDocument();
  });

  it("Nova paciente is created inline and chosen", async () => {
    api.post.mockImplementation(async (path: string) => (path === "/api/clients" ? { data: paciente({ id: "p3", name: "Dora Paz" }) } : { data: { schedule_id: "x", session_id: null } }));
    abrir(DIA);
    fireEvent.click(await livre());
    fireEvent.click(await botao("Nova paciente"));
    fireEvent.change(screen.getByLabelText("Nome da paciente"), { target: { value: "Dora Paz" } });
    fireEvent.click(screen.getByRole("button", { name: "Cadastrar e escolher" }));
    expect(await screen.findByText("Dora Paz", { selector: "strong" })).toBeInTheDocument();
    expect(api.post).toHaveBeenCalledWith("/api/clients", { name: "Dora Paz" });
  });

  it("removing a weekly hour asks how far, and sends it", async () => {
    abrir(DIA);
    fireEvent.click(await livre());
    fireEvent.click(await botao("Retirar"));
    fireEvent.click(await botao("Este e os seguintes"));
    fireEvent.click(screen.getByRole("button", { name: "Retirar horário" }));
    await waitFor(() => expect(api.delete).toHaveBeenCalledWith("/api/portal-admin/calendar/slots/f1?scope=esta_e_seguintes&date=2026-12-28"));
  });

  it("Mudar horário sends the new time and scope", async () => {
    abrir(DIA);
    fireEvent.click(await livre());
    fireEvent.click(await botao("Mudar"));
    fireEvent.change(screen.getByLabelText("Hora"), { target: { value: "15:00" } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar horário" }));
    await waitFor(() => expect(api.patch).toHaveBeenCalledWith("/api/portal-admin/calendar/slots/f1", { start_time: "15:00", duration_min: 50, date: "2026-12-28", scope: "esta" }));
  });

  it("creates a free weekly hour, and a patient's hour, without the pointer", async () => {
    api.post.mockResolvedValue({ data: { id: "f2" } });
    abrir(DIA);
    fireEvent.click(await botao("Criar horário"));
    fireEvent.change(await screen.findByLabelText("Hora"), { target: { value: "09:00" } });
    fireEvent.click(screen.getByRole("button", { name: "Criar" }));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/api/portal-admin/calendar/slots", { recurrence: "semanal", date: "2026-12-28", start_time: "09:00", duration_min: 50 }),
    );
    fireEvent.click(await botao("Criar horário"));
    fireEvent.click(await botao("De uma paciente"));
    fireEvent.click(screen.getByRole("button", { name: "Criar" }));
    expect(await screen.findByText("Escolha a paciente.")).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Bia Lima" }));
    fireEvent.click(screen.getByRole("button", { name: "Só uma vez" }));
    fireEvent.change(screen.getByLabelText("Hora"), { target: { value: "11:00" } });
    fireEvent.click(screen.getByRole("button", { name: "Criar" }));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/api/portal-admin/calendar/events", { client_id: "p1", recurrence: "unica", date: "2026-12-28", start_time: "11:00", duration_min: 50 }),
    );
  });

  it("on a phone there is no week of seven columns, and the month marks the days with hours", async () => {
    const media = { matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() };
    vi.stubGlobal("matchMedia", () => media);
    try {
      const { unmount } = abrir("/pacientes/agenda?v=semana&d=2026-12-28");
      expect(await livre()).toBeInTheDocument();
      expect(screen.queryByRole("button", { name: "Semana" })).toBeNull();
      expect(screen.getByRole("button", { name: "Dia" })).toHaveAttribute("aria-pressed", "true");
      unmount();
      abrir("/pacientes/agenda?v=mes&d=2026-12-28");
      fireEvent.click(await screen.findByRole("button", { name: "Segunda-feira, 28 de dezembro, com horários" }));
      expect(screen.getByTestId("where")).toHaveTextContent("v=dia&d=2026-12-28");
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("a forecast says why it is not a session yet; pending requests are linked", async () => {
    gets["/api/portal-admin/reschedule"] = { data: [pedido()] };
    abrir(DIA);
    fireEvent.click(await screen.findByRole("button", { name: /^Sessão prevista: Clara Reis/ }));
    expect(await screen.findByText(/uma semana antes/)).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: /1 pedido de remarcação/ })).toHaveAttribute("href", "/pacientes/remarcacoes");
  });

  it("someone who is not an admin can look and open, not create nor change", async () => {
    state.isAdmin = false;
    abrir(DIA);
    fireEvent.click(await livre());
    expect(await screen.findByText(/Só quem administra a conta/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Criar horário" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Retirar" })).toBeNull();
  });

  it("a failed read says so with a retry, never an empty calendar", async () => {
    gets["/api/portal-admin/calendar"] = new ApiError(500, "x", {});
    abrir(DIA);
    expect(await botao("Tentar de novo")).toBeInTheDocument();
    expect(screen.queryByRole("grid", { name: "Grade de horários" })).toBeNull();
  });
});

describe("Quem lê as anotações", () => {
  const abrirLeitura = () => abrir("/configuracoes/leitura", "/configuracoes/*", <Configuracoes />);

  it("lists the team and authorizes one person", async () => {
    abrirLeitura();
    const linha = await screen.findByTestId("leitora-u1");
    gets["/api/portal-admin/clinicians"] = () => new Promise(() => {});
    api.put.mockResolvedValueOnce({ data: [{ user_id: "u1", granted_at: "2026-12-22T10:00:00-03:00" }] });
    fireEvent.click(within(linha).getByRole("button", { name: /Autorizar/ }));
    await confirmar("Autorizar leitura");
    await waitFor(() => expect(api.put).toHaveBeenCalledWith("/api/portal-admin/clinicians/u1", {}));
    expect(await within(screen.getByTestId("leitora-u1")).findByRole("button", { name: /Retirar/ })).toBeInTheDocument();
  });

  it("support acting on the account is told why it cannot authorize anyone", async () => {
    abrirLeitura();
    const linha = await screen.findByTestId("leitora-u1");
    api.put.mockRejectedValueOnce(recusa(403, "SOMENTE_TERAPEUTA"));
    fireEvent.click(within(linha).getByRole("button", { name: /Autorizar/ }));
    await confirmar("Autorizar leitura");
    expect(await screen.findByText(/Só quem administra esta conta/)).toBeInTheDocument();
  });

  it("is for admins only", async () => {
    state.isAdmin = false;
    abrirLeitura();
    expect(await screen.findByTestId("leitura-acesso-restrito")).toHaveTextContent("restrita a administradores");
    expect(api.get).not.toHaveBeenCalledWith("/api/portal-admin/clinicians");
  });
});
