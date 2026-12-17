/**
 * Each person of the sale linked to their Social Wiring lead (owner decision 2026-12-16): the team finds the person by name, phone, e-mail,
 * CPF or RG, links them to a side, swaps or takes them off; what SW already holds for them counts in the checklist and opens from the sale.
 * Every answer comes from the SW goldens.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { ChecklistPorEtapa } from "@/processos/components/caso/ChecklistPorEtapa";
import { PartesDaVenda } from "@/processos/components/caso/PartesDaVenda";
import { processoKeys } from "@/processos/hooks";
import type { CandidatoLead, CertidaoSolta, DocumentosDosLeads, PartesLeads, ProcessoFicha } from "@/processos/types";
import { adaptador, dados, golden, recusa } from "@/processos/testing/goldens";
import { ator, montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";
const vazio = dados<PartesLeads>("partes_leads_vazio");
const ligado = dados<PartesLeads>("partes_leads");
const [candidato] = dados<{ candidatos: CandidatoLead[] }>("partes_leads_busca").candidatos;

describe("Quem compra e quem vende", () => {
  it("procura o lead, liga como vendedor e a linha mostra a pessoa assim que a gaveta fecha", async () => {
    let partes: PartesLeads = vazio;
    const { api, chamadas } = adaptador({ ficha: "ficha_com_atendimento", over: {
      partesLeads: async () => partes,
      comando: async (id: string, evento: string, body: Record<string, unknown>, key: string) => {
        chamadas.push({ tipo: "comando", evento, id, body, key });
        partes = ligado;
        return golden(`cmd_${evento}`).response.body.data;
      },
    } as never });
    setProcessosApi(api);
    const qc = montarNo(<PartesDaVenda processoId={PID} />);
    ator.click(await screen.findByRole("button", { name: "Vincular vendedor ao lead" }));
    ator.type(screen.getByRole("textbox", { name: "Procurar o lead" }), "vendedora");
    const lista = await screen.findByRole("list", { name: "Leads encontrados" });
    const opcao = within(lista).getByRole("button", { name: new RegExp(candidato.nome!) });
    expect(opcao).toHaveTextContent(candidato.cpf!);                                         // masked by SW: tells homonyms apart
    ator.click(opcao);
    ator.click(screen.getByRole("button", { name: "Ligar à venda" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0].evento).toBe("parte_vinculada_ao_lead");
    expect(chamadas[0].body).toEqual({ expected_version: vazio.versao, lado: "vendedor", cliente_id: candidato.cliente_id });
    const linha = await screen.findByTestId("parte-vinculada");
    expect(linha).toHaveTextContent(`Lead no Social Wiring: ${ligado.vendedor[0].nome}`);
    expect(qc.getQueryData(processoKeys.partesLeads(PID))).toEqual(ligado);                   // filled by the write, not by a later refetch
  });

  it("sugere o lead da proposta como comprador e liga com um clique", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_com_atendimento" });
    setProcessosApi(api);
    montarNo(<PartesDaVenda processoId={PID} />);
    expect(vazio.sugestao_comprador).not.toBeNull();
    expect(await screen.findByTestId("sugestao-comprador")).toHaveTextContent(vazio.sugestao_comprador!.nome!);
    ator.click(screen.getByRole("button", { name: "Ligar como comprador" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ evento: "parte_vinculada_ao_lead", body: { lado: "comprador", cliente_id: vazio.sugestao_comprador!.cliente_id } });
  });

  it("tira uma pessoa da venda com uma correção", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_com_atendimento", over: { partesLeads: async () => ligado } as never });
    setProcessosApi(api);
    montarNo(<PartesDaVenda processoId={PID} />);
    const p = ligado.vendedor[0];
    ator.click(await screen.findByRole("button", { name: `Tirar ${p.nome} da venda` }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0].evento).toBe("vinculo_da_parte_corrigido");
    expect(chamadas[0].body).toEqual({ expected_version: ligado.versao, lado: "vendedor", cliente_id: p.cliente_id, novo_cliente_id: null });
  });

  it("uma recusa do servidor aparece na gaveta, com as palavras dele", async () => {
    const g = golden("err_parte_ja_vinculada");
    const { api } = adaptador({ ficha: "ficha_com_atendimento", over: {
      comando: async () => { throw recusa(g.response.status, g.response.body); },
    } as never });
    setProcessosApi(api);
    montarNo(<PartesDaVenda processoId={PID} />);
    ator.click(await screen.findByRole("button", { name: "Vincular comprador ao lead" }));
    ator.type(screen.getByRole("textbox", { name: "Procurar o lead" }), "vendedora");
    ator.click(within(await screen.findByRole("list", { name: "Leads encontrados" })).getAllByRole("button")[0]);
    ator.click(screen.getByRole("button", { name: "Ligar à venda" }));
    expect(await screen.findByText(g.response.body.detail)).toBeInTheDocument();
  });
});

describe("Ninguém encontrado, atendimento e certidões sem dono", () => {
  it("cadastra a pessoa no Social Wiring e liga a ela na mesma ação", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_com_atendimento", over: { buscarLeads: async () => ({ candidatos: [] }) } as never });
    setProcessosApi(api);
    montarNo(<PartesDaVenda processoId={PID} />);
    ator.click(await screen.findByRole("button", { name: "Vincular comprador ao lead" }));
    ator.type(screen.getByRole("textbox", { name: "Procurar o lead" }), "Pessoa Nova");
    ator.click(await screen.findByRole("button", { name: /cadastrar no Social Wiring/ }));
    expect(screen.getByRole("textbox", { name: "Nome completo" })).toHaveValue("Pessoa Nova");
    expect(screen.getByRole("button", { name: "Cadastrar e ligar" })).toBeDisabled();             // a phone or an e-mail is needed
    ator.type(screen.getByRole("textbox", { name: "Telefone" }), "(11) 90000-3333");
    ator.click(screen.getByRole("button", { name: "Cadastrar e ligar" }));
    await waitFor(() => expect(chamadas).toHaveLength(2));
    expect(chamadas[0]).toMatchObject({ tipo: "cadastro", body: { nome: "Pessoa Nova", telefone: "(11) 90000-3333" } });
    const nova = dados<CandidatoLead>("partes_leads_cadastro");
    expect(chamadas[1]).toMatchObject({ evento: "parte_vinculada_ao_lead", body: { lado: "comprador", cliente_id: nova.cliente_id } });
  });

  it("cada opção mostra o atendimento da pessoa e se é deste imóvel", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_com_atendimento" }).api);
    montarNo(<PartesDaVenda processoId={PID} />);
    ator.click(await screen.findByRole("button", { name: "Vincular vendedor ao lead" }));
    ator.type(screen.getByRole("textbox", { name: "Procurar o lead" }), "vendedora");
    const opcao = within(await screen.findByRole("list", { name: "Leads encontrados" })).getAllByRole("button")[0];
    expect(opcao).toHaveTextContent(`Atendimento: ${candidato.atendimentos![0].imoveis[0]}`);
    expect(opcao).toHaveTextContent("Atendimento deste imóvel");
  });

  it("sugere ligar o atendimento único da pessoa neste imóvel", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_com_atendimento", over: { partesLeads: async () => ligado } as never });
    setProcessosApi(api);
    montarNo(<PartesDaVenda processoId={PID} />);
    expect(ligado.atendimento_sugerido).toBeTruthy();
    ator.click(within(await screen.findByTestId("atendimento-sugerido")).getByRole("button", { name: "Ligar este atendimento" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ evento: "atendimento_vinculado", body: { atendimento_id: ligado.atendimento_sugerido!.atendimento_id, contrato_id: null } });
  });

  it("oferece as certidões sem dono e liga só quando a equipe confirma", async () => {
    const soltas = dados<{ consultas: CertidaoSolta[] }>("certidoes_soltas");
    let servidor = soltas;                                                                    // what SW answers before / after the link
    const { api, chamadas } = adaptador({ ficha: "ficha_com_atendimento", over: {
      partesLeads: async () => ligado, certidoesSoltas: async () => servidor,
      vincularCertidaoSolta: async (id: string, consulta: string, cliente: string, key: string) => {
        chamadas.push({ tipo: "certidao", id, body: { consulta_id: consulta, cliente_id: cliente }, key });
        servidor = { consultas: [] };
        return dados("certidao_solta_vinculada");
      },
    } as never });
    setProcessosApi(api);
    montarNo(<PartesDaVenda processoId={PID} />);
    const [c] = soltas.consultas;
    const bloco = await screen.findByTestId("certidoes-sem-dono");
    expect(bloco).toHaveTextContent(c.documento!);
    expect(chamadas).toHaveLength(0);
    ator.click(within(bloco).getByRole("button", { name: `São de ${c.para.nome}` }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0]).toMatchObject({ tipo: "certidao", body: { consulta_id: c.consulta_id, cliente_id: c.para.cliente_id } });
    await waitFor(() => expect(screen.queryByTestId("certidoes-sem-dono")).toBeNull());     // the offer leaves in the same write
  });
});

describe("Documentos que estão no Social Wiring", () => {
  const etapas = dados<ProcessoFicha>("ficha_com_atendimento").documentos_por_etapa ?? [];
  const doLead = dados<DocumentosDosLeads>("documentos_dos_leads");

  it("contam como recebidos, dizem de qual lead vieram e abrem daqui", async () => {
    const abertos: string[] = [];
    vi.spyOn(window, "open").mockImplementation(() => null);
    setProcessosApi(adaptador({ over: {
      documentosDosLeads: async () => doLead,
      documentoDoLeadAcesso: async (_id: string, origem: string, doc: string) => { abertos.push(`${origem}:${doc}`); return { url: "https://arquivos.invalid/x", expires_at: null }; },
    } as never }).api);
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas} />);
    const completa = doLead.linhas.find((l) => l.completo && etapas.some((e) => e.itens.some((i) => i.chave === l.chave && i.parte === l.parte && i.situacao === "falta")));
    expect(completa).toBeDefined();
    const linha = await waitFor(() => {
      const el = document.querySelector(`[data-no-lead][data-chave="${completa!.chave}"]`);
      expect(el).not.toBeNull();
      return el as HTMLElement;
    });
    expect(linha).toHaveTextContent(`no Social Wiring (lead ${completa!.documentos[0].pessoa})`);
    expect(linha.querySelector("input[type=file]")).toBeNull();
    ator.click(within(linha).getAllByRole("button", { name: /Abrir/ })[0]);
    await waitFor(() => expect(abertos).toEqual([`${completa!.documentos[0].origem}:${completa!.documentos[0].documento_id}`]));
  });

  it("sem ninguém ligado, a lista continua pedindo o envio", async () => {
    setProcessosApi(adaptador().api);
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas} />);
    await screen.findByLabelText("Quem deveria ter coletado");
    expect(document.querySelector("[data-no-lead]")).toBeNull();
  });
});
