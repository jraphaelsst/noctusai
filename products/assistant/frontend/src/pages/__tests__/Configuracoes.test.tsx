/**
 * Route test: `/configuracoes/*` -- the seed `SectionTabsPage` mount redirects the bare base to the first tab; the owner's "Leads" and
 * "Processos" tabs show only to the owner of each module and each save sends the body the server expects (Leads answers from the
 * backend goldens; Processos' configuration has no golden yet, so its reads/answers are built from the `equipe` golden's people).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { ApiError } from "@noctusai/lib";

vi.mock("@noctusai/seed/infra", () => ({
  useAuthStore: (sel: (s: { user: { email: string } }) => unknown) => sel({ user: { email: "a@b.co" } }),
}));
vi.mock("@noctusai/lib/design-system", async (orig) => ({
  ...(await orig<object>()),
  useEffectiveSSOContext: () => ({ org: { name: "Acme", role: "owner" } }),
}));

import Configuracoes from "../Configuracoes";
import { setPreVendaApi } from "@/leads/api";
import { adaptador as adaptadorLeads, dados as dadosLeads, golden as goldenLeads } from "@/leads/testing/goldens";
import { setPlanilhaApi } from "@/leads/planilha/api";
import { adaptador as adaptadorPlanilha } from "@/leads/planilha/testing/goldens";
import { setProcessosApi } from "@/processos/api";
import { adaptador as adaptadorProcessos } from "@/processos/testing/goldens";
import { cliente } from "@/processos/testing/montar";
import { setConfiguracoesApi, type ConfiguracaoProcessos, type ConfiguracoesApi } from "@/configuracoes/api";
import { MENSAGEM_DESATUALIZADO } from "@/configuracoes/hooks";

const GILSON = "00000000-0000-4000-8000-000000000001";
const MARINA = "00000000-0000-4000-8000-000000000002";
const JOSI = "00000000-0000-4000-8000-000000000003";

const cfgProcessos = (o: Partial<ConfiguracaoProcessos> = {}): ConfiguracaoProcessos => ({
  responsavel_padrao: { user_id: GILSON, capacidade: "processos.responsavel", problema: null },
  responsavel_pos_venda: { user_id: MARINA, capacidade: "processos.pos_venda", problema: null },
  aprovadores: [MARINA],
  avisos_implantacao: [],
  validos: true,
  versao: "v1",
  ...o,
});

interface Gravado { metodo: string; args: unknown[] }
function configApi(over: Partial<ConfiguracoesApi> = {}) {
  const gravados: Gravado[] = [];
  const api: ConfiguracoesApi = {
    equipeLeads: async () => dadosLeads("equipe"),
    definirPapeis: async (...args) => { gravados.push({ metodo: "definirPapeis", args }); return dadosLeads("put_equipe"); },
    salvarConfiguracaoLeads: async (...args) => { gravados.push({ metodo: "salvarConfiguracaoLeads", args }); return dadosLeads("put_configuracao"); },
    configuracaoProcessos: async () => cfgProcessos(),
    salvarConfiguracaoProcessos: async (...args) => { gravados.push({ metodo: "salvarConfiguracaoProcessos", args }); return cfgProcessos({ versao: "v2" }); },
    ...over,
  };
  setConfiguracoesApi(api);
  return gravados;
}

function montar(path: string, { donoLeads = true, donoProcessos = true } = {}) {
  setPreVendaApi(adaptadorLeads({ papeis: donoLeads ? ["dono"] : ["coordenacao"] }).api);
  setProcessosApi(adaptadorProcessos({ papel: donoProcessos ? "dono" : "corretor" }).api);
  render(
    <QueryClientProvider client={cliente()}>
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/configuracoes/*" element={<Configuracoes />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

afterEach(() => {
  cleanup();
  setPreVendaApi(null);
  setPlanilhaApi(null);
  setProcessosApi(null);
  setConfiguracoesApi(null);
});

describe("Configuracoes", () => {
  it("redirects the bare base to the Conta tab and shows the identity", async () => {
    configApi();
    montar("/configuracoes");
    expect(await screen.findByTestId("section-panel-conta")).toBeInTheDocument();
    expect(screen.getByText("a@b.co")).toBeInTheDocument();
    expect(screen.getByText("Acme")).toBeInTheDocument();
  });

  it("hides Leads and Processos from someone who is not the owner (a deep link lands on Conta)", async () => {
    configApi();
    montar("/configuracoes/leads", { donoLeads: false, donoProcessos: false });
    expect(await screen.findByTestId("section-panel-conta")).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: /Leads/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: /Processos/ })).not.toBeInTheDocument();
  });

  it("Relatórios and Canais e atendentes are the owner's too", async () => {
    await Promise.all([import("@/configuracoes/RelatoriosLeadsConfig"), import("@/configuracoes/CadastrosLeadsConfig")]); // the first load of a lazy tab is not what is timed here
    configApi();
    setPlanilhaApi(adaptadorPlanilha().api);
    montar("/configuracoes/relatorios", { donoLeads: false });
    expect(await screen.findByTestId("section-panel-conta")).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: /Relatórios|Canais/ })).not.toBeInTheDocument();
    cleanup();
    montar("/configuracoes/relatorios");
    expect(await screen.findByRole("switch", { name: "Relatório do mês" })).toBeInTheDocument();
    cleanup();
    montar("/configuracoes/cadastros");
    expect(await screen.findByTestId("cadastro-atendentes")).toBeInTheDocument();
  });

  it("Leads: a team switch saves at once with the person's roles", async () => {
    const gravados = configApi();
    montar("/configuracoes/leads");
    const sw = await screen.findByRole("switch", { name: "Gerência — Dono Teste" });
    await act(async () => { fireEvent.click(sw); });
    expect(gravados[0].metodo).toBe("definirPapeis");
    const [userId, papeis, key] = gravados[0].args as [string, string[], string];
    expect(userId).toBe(GILSON);
    expect(papeis).toEqual(goldenLeads("put_equipe").request.body.papeis);
    expect(key).toEqual(expect.any(String));
  });

  it("Leads: Salvar sends the whole stored configuration, only the reasons and the responsible changed", async () => {
    const gravados = configApi();
    montar("/configuracoes/leads");
    const salvar = await screen.findByRole("button", { name: "Salvar" });
    expect(salvar).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Nome do motivo 1"), { target: { value: "Não quer mais" } });
    fireEvent.change(screen.getByLabelText("Novo motivo"), { target: { value: "Achou caro demais" } });
    fireEvent.click(screen.getByRole("button", { name: /Adicionar/ }));
    fireEvent.click(screen.getByRole("button", { name: "Tirar Comprou com outra pessoa" }));
    fireEvent.change(screen.getByLabelText("Responsável padrão"), { target: { value: "00000000-0000-4000-8000-000000000002" } });
    expect(screen.getByText(/não salv/i)).toBeInTheDocument();
    await act(async () => { fireEvent.click(salvar); });

    const lido = dadosLeads("configuracao");
    const [body] = gravados[0].args as [{ versao_base: number; conteudo: Record<string, unknown> }];
    expect(body.versao_base).toBe(lido.versao);
    expect(body.conteudo).toEqual({
      ativo: lido.ativo,
      entrada: { ...lido.entrada, responsavel_id: "00000000-0000-4000-8000-000000000002" },
      rotulos: lido.rotulos,
      motivos: [
        { chave: "sem_interesse", rotulo: "Não quer mais" },
        ...lido.motivos.slice(2),
        { chave: "achou_caro_demais", rotulo: "Achou caro demais" },
      ],
    });
  });

  it("Leads: a 409 is shown next to Salvar and the typed changes stay", async () => {
    configApi({
      salvarConfiguracaoLeads: async () => { throw new ApiError(409, "conflito", { code: "versao_desatualizada", detail: "Este atendimento mudou.", versao_atual: 2 }); },
    });
    montar("/configuracoes/leads");
    fireEvent.change(await screen.findByLabelText("Nome do motivo 1"), { target: { value: "Desistiu" } });
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Salvar" })); });
    expect(await screen.findByText(MENSAGEM_DESATUALIZADO)).toBeInTheDocument();
    expect(screen.getByLabelText("Nome do motivo 1")).toHaveValue("Desistiu");
  });

  it("Processos: Salvar sends both responsibles, the approvers and the version read", async () => {
    const gravados = configApi();
    montar("/configuracoes/processos");
    const pos = await screen.findByLabelText("Responsável pelo pós-venda");
    // only active staff can be chosen (no broker, no inactive person)
    expect(within(pos).queryByText("Corretor A")).not.toBeInTheDocument();
    expect(within(pos).queryByText("Inativo")).not.toBeInTheDocument();
    fireEvent.change(pos, { target: { value: JOSI } });
    fireEvent.click(screen.getByRole("switch", { name: "Pode aprovar o contrato — Josi" }));
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Salvar" })); });
    expect(gravados[0].args[0]).toEqual({ versao_base: "v1", responsavel_padrao: GILSON, responsavel_pos_venda: JOSI, aprovadores: [JOSI, MARINA].sort(), avisos_implantacao: [] });
  });

  it("Processos: Modo implantação explains itself, shows off/on and Salvar sends the chosen people", async () => {
    const gravados = configApi();
    montar("/configuracoes/processos");
    expect(await screen.findByText(/todos os avisos dos processos vão para as pessoas escolhidas/)).toBeInTheDocument();
    expect(screen.getByTestId("cfg-implantacao-estado")).toHaveTextContent("Desligado");
    fireEvent.click(screen.getByRole("switch", { name: "Recebe todos os avisos — Josi" }));
    expect(screen.getByTestId("cfg-implantacao-estado")).toHaveTextContent("Ligado");
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Salvar" })); });
    expect(gravados[0].args[0]).toMatchObject({ versao_base: "v1", avisos_implantacao: [JOSI] });
  });

  it("Processos: a 409 is shown next to Salvar", async () => {
    configApi({
      salvarConfiguracaoProcessos: async () => { throw new ApiError(409, "conflito", { code: "versao_desatualizada", detail: "x", versao_atual: "v9" }); },
    });
    montar("/configuracoes/processos");
    fireEvent.change(await screen.findByLabelText("Responsável padrão das etapas"), { target: { value: MARINA } });
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Salvar" })); });
    expect(await screen.findByText(MENSAGEM_DESATUALIZADO)).toBeInTheDocument();
  });
});
