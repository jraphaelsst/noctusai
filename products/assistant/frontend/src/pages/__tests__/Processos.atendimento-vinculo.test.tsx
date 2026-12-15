/**
 * The sale and its card_hub atendimento (owner decision 2026-12-14): what the atendimento holds counts and is not asked again; the contract
 * waits for the complete documentation, and says which document and where; the team picks, changes or takes off the atendimento.
 * Every answer comes from the SW goldens.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";

vi.mock("sonner", () => ({ toast: Object.assign(vi.fn(), { success: vi.fn(), error: vi.fn() }) }));

import { setProcessosApi } from "@/processos/api";
import { Arquivos } from "@/processos/components/CasoSecoes";
import { EnviarContrato } from "@/processos/components/EnviarContrato";
import { avisoSemOsDoCard } from "@/processos/components/Passos";
import { ChecklistPorEtapa } from "@/processos/components/caso/ChecklistPorEtapa";
import { processoKeys } from "@/processos/hooks";
import type { AtendimentosDaVenda, DocumentosDoAtendimento, Passo, ProcessoFicha, ProntidaoMinuta } from "@/processos/types";
import { adaptador, dados, golden, recusa } from "@/processos/testing/goldens";
import { ator, montarNo } from "@/processos/testing/montar";

afterEach(() => { cleanup(); setProcessosApi(null); });

const PID = "00000000-0000-4000-8000-000000000001";
const incompleta = dados<ProntidaoMinuta>("minuta_prontidao_com_atendimento");
const LIGADA = {
  prontidaoMinuta: async () => incompleta,
  atendimentosDaVenda: async () => dados("atendimentos_da_venda"),
  documentosDoAtendimento: async () => dados("documentos_do_atendimento"),
} as never;

describe("O contrato espera a documentação completa", () => {
  it("desliga 'Gerar minuta' e 'Enviar contrato' e diz quais documentos faltam, por etapa", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_contrato__em_redacao", over: LIGADA });
    setProcessosApi(api);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    const lista = await screen.findByTestId("minuta-documentos-faltando");
    expect(incompleta.documentos_faltando.length).toBeGreaterThan(0);
    for (const d of incompleta.documentos_faltando) {
      expect(within(lista).getByRole("button", { name: d.rotulo })).toBeInTheDocument();
      expect(lista).toHaveTextContent(d.etapa_rotulo);
    }
    expect(screen.getByRole("button", { name: "Gerar minuta" })).toBeDisabled();
    expect(await screen.findByTestId("contrato-espera-documentos")).toHaveTextContent(/para o contrato entrar no sistema/);
    expect(screen.queryByText("PDF, foto ou Word, até 50 MB.")).toBeNull();
    expect(chamadas).toHaveLength(0);
  });

  it("mostra os dois valores quando a venda e o atendimento discordam, e o que ninguém conferiu", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao", over: LIGADA }).api);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    const difs = await screen.findByTestId("minuta-diferencas");
    expect(incompleta.diferencas.length).toBeGreaterThan(0);
    for (const d of incompleta.diferencas) { expect(difs).toHaveTextContent(`Na venda: ${d.venda}`); expect(difs).toHaveTextContent(`No atendimento: ${d.atendimento}`); }
    expect(screen.getByTestId("minuta-a-conferir")).toHaveTextContent(incompleta.a_conferir[0]);
  });

  it("documentos e dados que faltam são duas listas", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao" }).api);
    const p = dados<ProntidaoMinuta>("minuta_prontidao");
    expect(p.faltando.length && p.documentos_faltando.length).toBeTruthy();
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    const docs = await screen.findByTestId("minuta-documentos-faltando");
    const lista = screen.getByTestId("minuta-faltando");
    for (const f of p.faltando) expect(lista).toHaveTextContent(f.rotulo);
    expect(docs).not.toContainElement(lista);
  });

  it("com tudo pronto o botão abre", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao", over: { prontidaoMinuta: async () => dados("minuta_prontidao_pronta") } as never }).api);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    expect(await screen.findByTestId("minuta-pronta")).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole("button", { name: "Gerar minuta" })).toBeEnabled());
  });

  it("uma recusa do servidor no clique mostra os documentos que ele disse", async () => {
    const g = golden("err_documentos_faltando");
    // the readiness read was stale ("pronto"); the click's refusal is the truth, and the re-read that follows it says the same thing
    let leitura: ProntidaoMinuta = dados("minuta_prontidao_pronta");
    setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao", over: {
      prontidaoMinuta: async () => leitura,
      gerarMinuta: async () => { leitura = { ...leitura, pronto: false, documentos_faltando: g.response.body.documentos_faltando }; throw recusa(g.response.status, g.response.body); },
    } as never }).api);
    const qc = montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    const btn = await screen.findByRole("button", { name: "Gerar minuta" });
    await waitFor(() => expect(btn).toBeEnabled());
    ator.click(btn);
    expect(await screen.findByTestId("minuta-documentos-faltando")).toHaveTextContent(g.response.body.documentos_faltando[0].rotulo);
    await waitFor(() => expect(btn).toBeDisabled());
    leitura = dados("minuta_prontidao_pronta");
    await qc.invalidateQueries({ queryKey: processoKeys.prontidaoMinuta(PID) });                // the document arrived: the same "pronto" as before is read
    await waitFor(() => expect(btn).toBeEnabled());
    expect(screen.queryByTestId("minuta-documentos-faltando")).toBeNull();
  });

  it("o passo 'Enviar contrato' leva aos documentos da venda", async () => {
    setProcessosApi(adaptador({ over: LIGADA }).api);
    montarNo(<EnviarContrato processoId={PID} rotulo="Enviar contrato" destaque />);
    expect(await screen.findByRole("link", { name: "Ver quais" })).toHaveAttribute("href", `/processos/${PID}/documentos`);
  });

  it("marcar um documento atualiza a lista do que falta", async () => {
    let lidas = 0;
    setProcessosApi(adaptador({ ficha: "ficha_com_atendimento", over: {
      ...(LIGADA as object), prontidaoMinuta: async () => { lidas += 1; return incompleta; },
      marcarDocumento: async (_id: string, body: unknown) => body,
    } as never }).api);
    montarNo(<>
      <ChecklistPorEtapa processoId={PID} etapas={dados<ProcessoFicha>("ficha_com_atendimento").documentos_por_etapa ?? []} />
      <Arquivos processoId={PID} etapaAtual="contrato" comContrato />
    </>);
    const [falta] = incompleta.documentos_faltando;
    // the button needs documentos + minuta + prontidão loaded in turn: under the
    // full suite's load that chain outlives the 1s default (red on run 49673981521,
    // green alone on 49674509538), so it gets the suite's 3s chain budget.
    const item = await screen.findByRole("button", { name: falta.rotulo }, { timeout: 3000 });
    await waitFor(() => expect(lidas).toBe(1));
    ator.click(item);
    expect(document.activeElement).toHaveAttribute("data-chave", falta.chave);                 // it leads to the row of the checklist
    ator.click(within(document.activeElement as HTMLElement).getByRole("button", { name: /não se aplica/i }));
    await waitFor(() => expect(lidas).toBeGreaterThan(1));
  });
});

describe("Documentos que estão no card do atendimento", () => {
  const etapas = dados<ProcessoFicha>("ficha_com_atendimento").documentos_por_etapa ?? [];
  const doCard = dados<DocumentosDoAtendimento>("documentos_do_atendimento");

  it("aparecem como recebidos, dizem de onde vieram e não pedem envio", async () => {
    setProcessosApi(adaptador({ over: LIGADA }).api);
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas} />);
    const completas = doCard.linhas.filter((l) => l.completo);
    expect(completas.length).toBeGreaterThan(0);
    for (const l of completas) {
      const linha = await waitFor(() => {
        const el = document.querySelector(`[data-no-card][data-chave="${l.chave}"]`);
        expect(el).not.toBeNull();
        return el as HTMLElement;
      });
      expect(linha).toHaveTextContent("no card do atendimento");
      expect(within(linha).queryAllByRole("button")).toHaveLength(0);
      expect(linha.querySelector("input[type=file]")).toBeNull();
    }
  });

  it("uma venda sem atendimento ligado continua pedindo o envio", async () => {
    setProcessosApi(adaptador().api);
    montarNo(<ChecklistPorEtapa processoId={PID} etapas={etapas} />);
    await screen.findByLabelText("Quem deveria ter coletado");
    expect(document.querySelector("[data-no-card]")).toBeNull();
  });

  it("o aviso de um passo não cobra o que o card já tem", () => {
    const rotulos = doCard.linhas.filter((l) => l.completo).map((l) => l.rotulo);
    const passo = (docs: string[]) => ({ aviso_documentos: "aviso do servidor", documentos_faltando: docs }) as unknown as Passo;
    expect(avisoSemOsDoCard(passo(rotulos), doCard)).toBeNull();
    expect(avisoSemOsDoCard(passo(["Outro papel"]), doCard)).toBe("aviso do servidor");
    const misto = avisoSemOsDoCard(passo([...rotulos, "Outro papel"]), doCard)!;
    expect(misto).toContain("Outro papel");
    expect(misto).not.toContain(rotulos[0]);
  });
});

describe("Qual é o atendimento desta venda", () => {
  it("escolhe um dos candidatos e envia o que o servidor espera", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_contrato__em_redacao", over: { atendimentosDaVenda: async () => dados("atendimentos_sem_vinculo") } as never });
    setProcessosApi(api);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    ator.click(await screen.findByRole("button", { name: "Escolher atendimento" }));
    const [a] = dados<AtendimentosDaVenda>("atendimentos_sem_vinculo").candidatos.filter((c) => c.pode_escolher);
    const lista = await screen.findByRole("list", { name: "Atendimentos encontrados" });
    ator.click(within(lista).getAllByRole("button", { name: new RegExp(a.imoveis[0]) })[0]);
    ator.click(screen.getByRole("button", { name: "Ligar à venda" }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0].evento).toBe("atendimento_vinculado");
    expect(chamadas[0].body).toMatchObject({ atendimento_id: a.atendimento_id, contrato_id: null });
  });

  it("um atendimento de outro imóvel aparece, mas não pode ser escolhido", async () => {
    setProcessosApi(adaptador({ ficha: "ficha_contrato__em_redacao", over: LIGADA }).api);
    const de_outro = dados<AtendimentosDaVenda>("atendimentos_da_venda").candidatos.filter((c) => !c.pode_escolher);
    expect(de_outro.length).toBeGreaterThan(0);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    ator.click(await screen.findByRole("button", { name: "Trocar" }));
    const lista = await screen.findByRole("list", { name: "Atendimentos encontrados" });
    expect(within(lista).getByRole("button", { name: /Trata de outro imóvel/ })).toBeDisabled();
  });

  it("tira a ligação com uma correção", async () => {
    const { api, chamadas } = adaptador({ ficha: "ficha_contrato__em_redacao", over: LIGADA });
    setProcessosApi(api);
    montarNo(<Arquivos processoId={PID} etapaAtual="contrato" comContrato />);
    ator.click(await screen.findByRole("button", { name: "Trocar" }));
    ator.click(await screen.findByRole("button", { name: /Tirar a ligação/ }));
    await waitFor(() => expect(chamadas).toHaveLength(1));
    expect(chamadas[0].evento).toBe("vinculo_do_atendimento_corrigido");
    expect(chamadas[0].body).toMatchObject({ atendimento_id: null });
  });
});
