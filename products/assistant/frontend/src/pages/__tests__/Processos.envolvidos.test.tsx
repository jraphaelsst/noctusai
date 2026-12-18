/**
 * Everyone of the sale and their role (owner decisions 2026-12-16): the spouse is recorded IN THIS SALE during the qualification, a missing
 * spouse or estado civil is a warning (never a block), a spouse of another sale is only offered, a company can be a party. Every answer
 * comes from the SW goldens.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { EnvolvidosDaVenda } from "@/processos/components/caso/EnvolvidosDaVenda";
import { processoKeys } from "@/processos/hooks";
import type { CandidatoEmpresa, CandidatoLead, EnvolvidosDaVenda as Envolvidos } from "@/processos/types";
import { adaptador, dados, golden } from "@/processos/testing/goldens";
import { ator, montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";
const antes = dados<Envolvidos>("partes_envolvidos_vazio");
const qualificacao = dados<Envolvidos>("partes_envolvidos_qualificacao");
const completo = dados<Envolvidos>("partes_envolvidos");
const comDono = dados<Envolvidos>("partes_envolvidos_dono_sugerido");
const [pessoa] = dados<{ candidatos: CandidatoLead[] }>("partes_leads_busca").candidatos;
const [empresa] = dados<{ candidatos: CandidatoEmpresa[] }>("partes_empresas_busca").candidatos;

function api(envolvidos: () => Envolvidos, depois?: () => void) {
  const a = adaptador({ ficha: "ficha_com_atendimento", over: {
    envolvidos: async () => envolvidos(),
    comando: async (id: string, evento: string, body: Record<string, unknown>, key: string) => {
      a.chamadas.push({ tipo: "comando", evento, id, body, key });
      depois?.();
      return golden("cmd_conjuge_vinculado").response.body.data;
    },
  } as never });
  setProcessosApi(a.api);
  return a;
}

describe("Cônjuges, procuradores, representantes e empresas", () => {
  it("antes do aceite não pede cônjuge; na qualificação avisa o que falta sem bloquear", async () => {
    expect(antes.qualificacao).toMatchObject({ aberta: false, pendencias: [] });
    api(() => antes);
    montarNo(<EnvolvidosDaVenda processoId={PID} />);
    await screen.findByTestId("envolvidos-da-venda");
    expect(screen.queryByTestId("qualificacao-pendencias")).toBeNull();
    cleanup();
    api(() => qualificacao);
    montarNo(<EnvolvidosDaVenda processoId={PID} />);
    const avisos = await screen.findByTestId("qualificacao-pendencias");
    expect(qualificacao.qualificacao.pendencias.map((p) => p.codigo)).toEqual(["conjuge_faltando"]);
    expect(avisos).toHaveTextContent(`Falta o cônjuge de ${qualificacao.qualificacao.pendencias[0].nome}`);
  });

  it("registra o cônjuge desta venda com o regime, e a linha aparece assim que a gaveta fecha", async () => {
    let atual = qualificacao;
    const { chamadas } = api(() => atual, () => { atual = completo; });
    const qc = montarNo(<EnvolvidosDaVenda processoId={PID} />);
    const vendedora = qualificacao.lados.vendedor[0];
    ator.click(await screen.findByRole("button", { name: "Adicionar cônjuge" }));
    ator.type(screen.getByRole("textbox", { name: "Procurar a pessoa" }), "vendedora");
    const lista = await screen.findByRole("list", { name: "Pessoas encontradas" });
    ator.click(within(lista).getByRole("button", { name: new RegExp(pessoa.nome!) }));
    ator.choose(screen.getByRole("combobox", { name: "Regime de bens" }), "comunhao_parcial");
    ator.click(screen.getByRole("button", { name: "Ligar à venda" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ evento: "conjuge_vinculado",
      body: { expected_version: qualificacao.versao, conjuge_de: vendedora.id, cliente_id: pessoa.cliente_id, regime_de_bens: "comunhao_parcial", data_casamento: null } });
    expect(await screen.findByTestId("envolvido-conjuge")).toHaveTextContent(`Cônjuge nesta venda: ${completo.lados.vendedor[0].conjuge!.nome}`);
    expect(qc.getQueryData(processoKeys.envolvidos(PID))).toEqual(completo);
  });

  it("sugere o proprietário do imóvel como vendedor e só liga com um clique da equipe", async () => {
    const [dono] = comDono.sugestoes_de_vendedor!;
    expect(dono).toMatchObject({ tipo: "pessoa", origem: "matricula", nome: "Proprietaria Exemplo" });
    expect(comDono.lados.vendedor).toEqual([]);
    const { chamadas } = api(() => comDono);
    montarNo(<EnvolvidosDaVenda processoId={PID} />);
    const sugestao = await screen.findByTestId("sugestao-vendedor");
    expect(sugestao).toHaveTextContent("Proprietaria Exemplo é proprietário(a) deste imóvel no Social Wiring");
    expect(sugestao).toHaveTextContent("registrado pela matrícula");
    expect(chamadas.filter((c) => c.tipo === "comando")).toHaveLength(0);
    ator.click(within(sugestao).getByRole("button", { name: "Ligar Proprietaria Exemplo como vendedor" }));
    await waitFor(() => expect(chamadas.filter((c) => c.tipo === "comando")).toHaveLength(1));
    expect(chamadas.find((c) => c.tipo === "comando")).toMatchObject({ evento: "parte_vinculada_ao_lead",
      body: { expected_version: comDono.versao, lado: "vendedor", cliente_id: dono.id } });
    for (const d of [antes, qualificacao, completo]) expect(d.sugestoes_de_vendedor).toEqual([]);
  });

  it("liga uma empresa como compradora e mostra o representante legal dela", async () => {
    const { chamadas } = api(() => qualificacao);
    montarNo(<EnvolvidosDaVenda processoId={PID} />);
    ator.click(await screen.findByRole("button", { name: "Adicionar empresa como comprador" }));
    ator.type(screen.getByRole("textbox", { name: "Procurar a empresa" }), "exemplo");
    const lista = await screen.findByRole("list", { name: "Empresas encontradas" });
    ator.click(within(lista).getByRole("button", { name: new RegExp(empresa.nome!) }));
    ator.click(screen.getByRole("button", { name: "Ligar à venda" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ evento: "participante_vinculado", body: { papel: "comprador", tipo: "empresa", id: empresa.empresa_id } });
    cleanup();
    api(() => completo);
    montarNo(<EnvolvidosDaVenda processoId={PID} />);
    expect(await screen.findByTestId("envolvido-representante_legal")).toHaveTextContent(completo.lados.comprador[0].representantes[0].nome!);
  });
});
