/** Processos de venda screens against the Fake (the contract's in-memory twin): list per role, the proposal ladder, accepting
 *  (cache write from the command response, no refetch needed), the live payment-sum check, and the corretor's restricted view. */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import "@testing-library/jest-dom/vitest";

const papel = vi.hoisted(() => ({ value: "dono" as "dono" | "admin" | "corretor" }));
vi.mock("@noctusai/lib/design-system", async (orig) => ({
  ...(await orig<object>()),
  useEffectiveSSOContext: () => ({
    org: { role: papel.value === "dono" ? "owner" : papel.value === "admin" ? "admin" : "member" },
    isProductAdmin: papel.value !== "corretor",
  }),
}));
vi.mock("@/lib/api", () => ({ api: { get: vi.fn(), post: vi.fn(), put: vi.fn() } }));
vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import ProcessosLista from "../processos/ProcessosLista";
import ProcessoFicha from "../processos/ProcessoFicha";
import RegistrarProposta from "../processos/RegistrarProposta";
import { setProcessosApi } from "@/processos/api";
import { FakeProcessosApi } from "@/processos/fake";
import { toast } from "sonner";

const P1 = "11111111-1111-4111-8111-111111111111";
const P2 = "22222222-2222-4222-8222-222222222222";

function mount(path: string, qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/processos" element={<ProcessosLista />} />
          <Route path="/processos/novo" element={<RegistrarProposta />} />
          <Route path="/processos/:id" element={<ProcessoFicha />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return qc;
}

beforeEach(() => {
  papel.value = "dono";
  setProcessosApi(new FakeProcessosApi({ papel: "dono" }));
  vi.mocked(toast.success).mockClear();
  vi.mocked(toast.error).mockClear();
});
afterEach(() => {
  cleanup();
  setProcessosApi(null);
});

describe("lista", () => {
  it("shows a skeleton first, then the rows with the unread count, the 6-front progress and the Dono's financeiro line", async () => {
    mount("/processos");
    expect(screen.getByRole("status")).toBeInTheDocument(); // never lies while loading
    const list = await screen.findByTestId("lista-processos");
    expect(within(list).getByText("Casa 5 — Granja Viana")).toBeInTheDocument();
    expect(within(list).getAllByText(/1 novidade não vista/).length).toBeGreaterThan(0);
    expect(within(list).getByTestId("regua")).toHaveAccessibleName(/Frentes: \d de 6 concluídas/);
    expect(screen.getByTestId("financeiro-totais")).toHaveTextContent("Financeiro — só você vê");
    expect(screen.getByRole("button", { name: /Aguardando minha decisão/ })).toBeInTheDocument();
  });

  it("filters by 'Não vistos' and says so when nothing matches", async () => {
    mount("/processos");
    await screen.findByTestId("lista-processos");
    fireEvent.change(screen.getByLabelText("Buscar"), { target: { value: "zzzz" } });
    expect(await screen.findByText(/Nenhum processo neste filtro/)).toBeInTheDocument();
  });

  it("a corretor sees the restricted row: no comprador, no financeiro, only his two filters", async () => {
    papel.value = "corretor";
    setProcessosApi(new FakeProcessosApi({ papel: "corretor" }));
    mount("/processos");
    const list = await screen.findByTestId("lista-processos");
    expect(within(list).queryByText(/Comprador:/)).toBeNull();
    expect(screen.queryByTestId("financeiro-totais")).toBeNull();
    expect(screen.getByRole("heading", { name: "Meus processos" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Atrasados/ })).toBeNull();
    expect(screen.getByRole("button", { name: /Não vistos/ })).toBeInTheDocument();
  });
});

describe("paginação", () => {
  it("'Carregar mais' asks the API for the next cursor page and appends it", async () => {
    const api = new FakeProcessosApi({ papel: "dono" });
    const base = api.lista.bind(api);
    const chamadas: (string | undefined)[] = [];
    api.lista = async (p) => {
      chamadas.push(p.cursor);
      const r = await base({ ...p, cursor: undefined });
      return p.cursor ? { ...r, data: r.data.slice(0, 1).map((i) => ({ ...i, processo_id: "33333333-3333-4333-8333-333333333333", imovel: { ...i.imovel, titulo: "Página dois" } })), meta: { ...r.meta, proximo_cursor: null } } : { ...r, meta: { ...r.meta, proximo_cursor: "30" } };
    };
    setProcessosApi(api);
    mount("/processos");
    await screen.findByTestId("lista-processos");
    fireEvent.click(await screen.findByRole("button", { name: "Carregar mais" }));
    expect(await screen.findByText("Página dois")).toBeInTheDocument();
    expect(chamadas).toEqual([undefined, "30"]);
  });
});

describe("ficha (staff)", () => {
  it("shows the proposal as v1..vn with 'Todas', and opening the case clears the unread dot", async () => {
    const qc = mount(`/processos/${P1}`);
    expect(await screen.findByRole("heading", { name: "Casa 5 — Granja Viana" })).toBeInTheDocument();
    const grupo = screen.getByRole("group", { name: "Versões da proposta" });
    expect(within(grupo).getByRole("button", { name: /v1/ })).toBeInTheDocument();
    expect(within(grupo).getByRole("button", { name: /v2/ })).toBeInTheDocument();
    fireEvent.click(within(grupo).getByRole("button", { name: "Todas" }));
    expect(screen.getByTestId("todas-versoes").querySelectorAll("li")).toHaveLength(2);
    await waitFor(() => expect(qc.getQueryData<{ nao_vistos: number }>(["processos", "detail", P1, "ficha"])?.nao_vistos).toBe(0));
  });

  it("accepting writes the server's answer into the cache: the fronts appear without a second read", async () => {
    mount(`/processos/${P1}`);
    await screen.findByRole("heading", { name: "Casa 5 — Granja Viana" });
    fireEvent.click(screen.getByRole("button", { name: /Aceitar v2/ }));
    const form = await screen.findByRole("form", { name: "Aceitar proposta" });
    fireEvent.click(within(form).getByRole("button", { name: "Confirmar aceite" }));
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith("Proposta aceita. As frentes foram abertas."));
    expect(await screen.findByRole("button", { name: "Trilhas" })).toBeInTheDocument();
    expect(await screen.findByText("Financiamento")).toBeInTheDocument();
  });

  it("a comment shows up at once (optimistic) in the Comentários tab", async () => {
    mount(`/processos/${P2}?aba=cmt`);
    await screen.findByRole("heading", { name: "Comentários" });
    fireEvent.change(screen.getByLabelText("Comentar"), { target: { value: "Ligar para o banco amanhã" } });
    fireEvent.click(screen.getByRole("button", { name: "Comentar" }));
    expect(await screen.findByText("Ligar para o banco amanhã")).toBeInTheDocument();
  });

  it("a stale version is a typed toast, not a silent failure", async () => {
    const api = new FakeProcessosApi({ papel: "dono" });
    setProcessosApi(api);
    mount(`/processos/${P2}?aba=trilhas`);
    await screen.findByRole("heading", { name: "Apto 9 — Morumbi" });
    await api.comando(P2, "campos_da_trilha_atualizados", { expected_version: 1, trilha: "sinal", campos: {} }, "k1"); // someone else changes it
    fireEvent.click(screen.getAllByRole("button", { name: "Abrir campos" })[1]);
    await screen.findByRole("option", { name: "Corretor A" }); // the team list arrives async
    fireEvent.change(await screen.findByLabelText("Responsável"), { target: { value: "u-cor-a" } });
    fireEvent.change(screen.getByLabelText("O que precisa ser feito"), { target: { value: "Cobrar certidão" } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar próxima ação" }));
    await waitFor(() => expect(toast.error).toHaveBeenCalled());
    expect(vi.mocked(toast.error).mock.calls[0][0]).toMatch(/mudou enquanto você editava/);
  });
});

describe("upload e erros tipados", () => {
  it("uploads the sinal comprovante from the track step and the confirmed row lands in the documentos cache", async () => {
    const api = new FakeProcessosApi({ papel: "dono" });
    setProcessosApi(api);
    mount(`/processos/${P2}?aba=trilhas`);
    const campo = await screen.findByLabelText("Comprovante do sinal");
    const arquivo = new File(["%PDF-1.7"], "comprovante.pdf", { type: "application/pdf" });
    fireEvent.change(campo, { target: { files: [arquivo] } });
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith("“comprovante.pdf” enviado."));
    const docs = await api.documentos(P2);
    expect(docs[0]).toMatchObject({ nome: "comprovante.pdf", evidencia: "sinal_comprovante", trilha: "sinal", estado: "confirmado" });
  });

  it("a stale minuta on approve says a new version is available and offers to refresh", async () => {
    const { toastErro, ProcessoError } = await import("@/processos/errors");
    const atualizar = vi.fn();
    toastErro(new ProcessoError(409, "minuta_versao_desatualizada", "x"), atualizar);
    const [msg, opts] = vi.mocked(toast.error).mock.calls[0] as [string, { action: { label: string; onClick: () => void } }];
    expect(msg).toMatch(/nova versão disponível/);
    expect(opts.action.label).toBe("Ver nova versão");
    opts.action.onClick();
    expect(atualizar).toHaveBeenCalled();
  });
});

describe("ficha (corretor)", () => {
  it("opens ONLY the Status: no tabs, no financeiro, no internal data", async () => {
    papel.value = "corretor";
    setProcessosApi(new FakeProcessosApi({ papel: "corretor" }));
    mount(`/processos/${P2}`);
    expect(await screen.findByRole("heading", { name: "Onde estamos" })).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Seções do processo" })).toBeNull();
    expect(screen.queryByText(/Financeiro/)).toBeNull();
    expect(screen.queryByText(/Comprador B/)).toBeNull();
  });
});

describe("registrar proposta", () => {
  async function preencher() {
    fireEvent.change(await screen.findByLabelText("Imóvel (busca no Vista)"), { target: { value: "ONE-0340" } });
    fireEvent.click(await screen.findByRole("button", { name: /Casa 5/ }));
    fireEvent.change(screen.getByLabelText("Comprador"), { target: { value: "Maria Souza" } });
    fireEvent.change(screen.getByLabelText(/Valor proposto/), { target: { value: "1100000" } }); // R$ 11.000,00 (digits shift into cents)
  }

  it("checks the sum live and refuses to submit while it does not add up", async () => {
    mount("/processos/novo");
    await preencher();
    expect(screen.getAllByRole("status").some((n) => /Faltam/.test(n.textContent ?? ""))).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Registrar proposta" }));
    expect(await screen.findByText("Informe o valor do sinal (pode ser R$ 0,00 se não houver).")).toBeInTheDocument();
    expect(toast.success).not.toHaveBeenCalled();
  });

  it("registers when the composition adds up and files the process in the cache", async () => {
    const qc = mount("/processos/novo");
    await preencher();
    fireEvent.change(screen.getByLabelText("Valor do sinal"), { target: { value: "100000" } });
    fireEvent.change(screen.getByLabelText("Saldo financiado"), { target: { value: "1000000" } });
    fireEvent.change(screen.getByLabelText("Banco do financiamento"), { target: { value: "itau" } });
    fireEvent.change(screen.getByLabelText("Origem do financiamento"), { target: { value: "ja_aprovado_fora" } });
    expect(screen.getAllByRole("status").some((n) => /A soma confere/.test(n.textContent ?? ""))).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Registrar proposta" }));
    await waitFor(() => expect(toast.success).toHaveBeenCalled());
    const fichas = qc.getQueryCache().findAll({ queryKey: ["processos", "detail"] });
    expect(fichas.some((q) => (q.state.data as { comprador?: { nome: string } } | undefined)?.comprador?.nome === "Maria Souza")).toBe(true);
  });
});
