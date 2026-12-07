import { describe, expect, it } from "vitest";

import { dados } from "../../testing/goldens";
import { FEITAS_POR_STATUS, TAREFAS, tarefasDaEtapa } from "./tarefas";
import { itensDoChecklist } from "./ChecklistDocumentos";
import type { EtapaVista } from "./modelo";

const catalogo = dados("catalogo") as { trilhas: { chave: string; subetapas: { codigo: string; terminal: boolean }[] }[] };
const estados = (trilha: string, codigo: string) => tarefasDaEtapa(trilha, "em_andamento", codigo).map((t) => t.estado);

describe("the task list of a stage, from the track status", () => {
  it("every status the server has is mapped, and no mapped status is unknown to the server", () => {
    for (const t of catalogo.trilhas) {
      expect(Object.keys(FEITAS_POR_STATUS[t.chave] ?? {}).sort(), t.chave).toEqual(t.subetapas.map((s) => s.codigo).sort());
      expect(TAREFAS[t.chave], t.chave).toBeTruthy();
    }
  });

  it("the terminal status of a stage has every task done", () => {
    for (const t of catalogo.trilhas) {
      for (const s of t.subetapas) {
        const feitas = FEITAS_POR_STATUS[t.chave]![s.codigo]!;
        if (s.terminal) expect(feitas, `${t.chave}/${s.codigo}`).toBe(TAREFAS[t.chave]!.length);
      }
    }
  });

  it("each status reads as expected, task by task (done, now, later)", () => {
    expect(estados("documentos", "a_solicitar")).toEqual(["agora", "depois"]);
    expect(estados("documentos", "completos")).toEqual(["feita", "agora"]);
    expect(estados("documentos", "aprovado_pelo_juridico")).toEqual(["feita", "feita"]);
    expect(estados("contrato", "em_redacao")).toEqual(["agora", "depois", "depois"]);
    expect(estados("contrato", "aguardando_aprovacao")).toEqual(["feita", "agora", "depois"]);
    expect(estados("contrato", "aguardando_assinatura")).toEqual(["feita", "feita", "agora"]);
    expect(estados("sinal", "aguardando_pagamento")).toEqual(["agora"]);
    expect(estados("financiamento", "analise_de_credito")).toEqual(["agora", "depois"]);
    expect(estados("financiamento", "contrato_banco_em_analise")).toEqual(["feita", "agora"]);
    expect(estados("escritura", "data_agendada")).toEqual(["feita", "agora"]);
    expect(estados("registro", "registro_protocolado")).toEqual(["feita", "agora"]);
    expect(estados("encerramento", "chaves_entregues")).toEqual(["feita", "agora"]);
  });

  it("a failure or a branch-away status never ticks what it did not finish", () => {
    expect(estados("financiamento", "credito_reprovado")).toEqual(["agora", "depois"]); // credit refused: not approved
    expect(estados("contrato", "devolvido_para_ajuste")).toEqual(["agora", "depois", "depois"]); // sent back: back to the start
    expect(estados("documentos", "certidao_positiva_em_analise")).toEqual(["feita", "agora"]); // a certificate with a finding: certificates not received
    expect(estados("registro", "registro_em_exigencia")).toEqual(["feita", "agora"]); // the notary raised a requirement: not ready
    expect(tarefasDaEtapa("financiamento", "em_andamento", "itbi_vencido").filter((t) => t.estado === "feita")).toHaveLength(1);
  });

  it("a finished stage has all done, one not started none, an unknown status counts nothing", () => {
    expect(tarefasDaEtapa("contrato", "concluida", null).every((t) => t.estado === "feita")).toBe(true);
    expect(tarefasDaEtapa("contrato", "nao_iniciada", null).every((t) => t.estado === "depois")).toBe(true);
    expect(estados("contrato", "um_status_novo")).toEqual(["agora", "depois", "depois"]);
  });
});

describe("the Documentos checklist reads the same task states as Etapas", () => {
  const etapa = (trilha: string, estado: EtapaVista["estado"], codigo: string | null): EtapaVista =>
    ({ trilha, rotulo: trilha, estado, situacao: null, explicacao: null, campos: [], tarefas: tarefasDaEtapa(trilha, estado, codigo), falta: null });
  const ok = (etapas: EtapaVista[]) => Object.fromEntries(itensDoChecklist(etapas, true).map((i) => [i.chave, i.ok]));

  it("a finished Documentos stage ticks buyer documents and certificates", () => {
    expect(ok([etapa("documentos", "concluida", "aprovado_pelo_juridico"), etapa("contrato", "em_andamento", "aguardando_aprovacao")]))
      .toEqual({ proposta: true, comprador: true, certidoes: true, contrato: true, sinal: false });
  });

  it("a stage still collecting leaves them open, and a certificate under analysis does not tick the certificates", () => {
    expect(ok([etapa("documentos", "em_andamento", "solicitados")])).toMatchObject({ comprador: false, certidoes: false });
    expect(ok([etapa("documentos", "em_andamento", "certidao_positiva_em_analise")])).toMatchObject({ comprador: true, certidoes: false });
  });

  it("with no stages yet (a proposal) nothing but the proposal is ticked", () => {
    expect(ok([])).toEqual({ proposta: true, comprador: false, certidoes: false, contrato: false, sinal: false });
  });
});
