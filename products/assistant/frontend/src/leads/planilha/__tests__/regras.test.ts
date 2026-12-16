/** The pure rules of the leads table: what is asked of the server, what a saved line does to a cached page, the dates and the words. */
import { describe, expect, it } from "vitest";

import { consultaDaTabela } from "../api";
import { aplicarNaPagina } from "../linhas";
import { PARAMS_PADRAO, andar, comparar, eventoEmPalavras, filtrosEmPalavras, limites, tituloDoRelatorio } from "../palavras";
import { corpo, golden } from "../testing/goldens";
import type { EventoRelatorio, LinhaLead, PaginaTabela, ParamsTabela } from "../types";

const p = (o: Partial<ParamsTabela> = {}): ParamsTabela => ({ ...PARAMS_PADRAO(), ref: "2026-11-30", ...o });
/** Every parameter of the golden request is asked by the screen, with the same value. */
const pede = (nome: string, params: ParamsTabela) => {
  const querido = new URLSearchParams(golden(nome).request.path.split("?")[1]);
  const pedido = new URLSearchParams(consultaDaTabela(params));
  for (const [k, v] of querido) expect(pedido.get(k), k).toBe(v);
  const extras = [...pedido.keys()].filter((k) => !querido.has(k) && k !== "page" && k !== "page_size");
  expect(extras).toEqual([]);
};

describe("what is asked of the server", () => {
  it("month and week go by a day inside them", () => {
    pede("tabela_mes", p());
    const semana = new URLSearchParams(golden("tabela_semana").request.path.split("?")[1]);
    pede("tabela_semana", p({ visao: "semana", ref: semana.get("ref")! }));
  });
  it("the filters go under the server's own names, only the ones that are on", () => {
    const q = new URLSearchParams(golden("tabela_filtrada").request.path.split("?")[1]);
    pede("tabela_filtrada", p({
      visao: q.get("visao") as ParamsTabela["visao"], ref: q.get("ref") ?? "", de: q.get("de") ?? "", ate: q.get("ate") ?? "", canal: q.get("origem_id") ?? "", atendente: q.get("atendente_id") ?? "",
      corretor: q.get("corretor_id") ?? "", transacao: q.get("transacao") ?? "", temperatura: q.get("temperatura") ?? "", imovel: q.get("imovel") ?? "", q: q.get("q") ?? "",
    }));
  });
});

describe("a saved line in a cached page", () => {
  const pagina = corpo<PaginaTabela>("tabela_mes");
  const nova = corpo<{ data: LinhaLead }>("lead_novo").data;
  it("a new one goes in by its date and is counted", () => {
    const d = aplicarNaPagina(pagina, p(), nova)!;
    expect(d.data[0].id).toBe(nova.id);
    expect(d.total).toBe(pagina.total + 1);
  });
  it("one outside the period or the filters is not shown, and an edit that leaves them takes it out", () => {
    expect(aplicarNaPagina(pagina, p(), { ...nova, data_entrada: "2026-12-01" })).toBe(pagina);
    expect(aplicarNaPagina(pagina, p({ canal: "outro" }), nova)).toBe(pagina);
    const saiu = aplicarNaPagina(pagina, p(), { ...pagina.data[0], data_entrada: "2026-10-05" })!;
    expect(saiu.data.map((l) => l.id)).not.toContain(pagina.data[0].id);
    expect(saiu.total).toBe(pagina.total - 1);
  });
  it("under a typed search only a line already there is rewritten (who matches is the server's)", () => {
    expect(aplicarNaPagina(pagina, p({ q: "ana" }), nova)).toBe(pagina);
    expect(aplicarNaPagina(pagina, p({ q: "ana" }), { ...pagina.data[1], cliente_nome: "Outro" })!.data[1].cliente_nome).toBe("Outro");
  });
});

describe("dates and words", () => {
  it("a week goes Monday to Sunday and a month step never skips one", () => {
    expect(limites("semana", "2026-11-29")).toEqual({ de: "2026-11-23", ate: "2026-11-29" });
    expect(limites("mes", "2028-02-10")).toEqual({ de: "2028-02-01", ate: "2028-02-29" });
    expect(andar("mes", "2026-01-31", 1)).toBe("2026-02-01");
    expect(andar("semana", "2026-01-01", -1)).toBe("2025-12-25");
  });
  it("names a report by its month, its week or its dates", () => {
    expect(tituloDoRelatorio({ kind: "mensal", periodo_inicio: "2026-11-01", periodo_fim: "2026-11-30" })).toBe("Leads de novembro de 2026");
    expect(tituloDoRelatorio({ kind: "semanal", periodo_inicio: "2026-11-23", periodo_fim: "2026-11-29" })).toBe("Leads da semana de 23/11/2026 a 29/11/2026");
    expect(tituloDoRelatorio({ kind: "personalizado", periodo_inicio: "2026-11-01", periodo_fim: "2026-11-15" })).toBe("Leads de 01/11/2026 a 15/11/2026");
  });
  it("no percentage is invented when there was nothing before", () => {
    expect(comparar(5, 1, 400)).toBe("1 (agora 5, +400%)");
    expect(comparar(5, 0, null)).toBe("0 (agora 5)");
  });
  it("a filter whose name is gone is never shown as a code", () => {
    expect(filtrosEmPalavras({ canal_id: ["sumiu"], transacao: "venda" }, corpo("opcoes").data)).toBe("Canal: um que não existe mais · Negócio: Venda");
    expect(filtrosEmPalavras({}, undefined)).toBeNull();
  });
  it("a delivery that did not leave is never said as sent", () => {
    const e = (event_type: string, canal: "whatsapp" | "email" | null, resultado: string | null, data = {}): EventoRelatorio => ({ id: "x", event_type, canal, resultado, data, occurred_at: "2026-12-01T12:00:00Z" });
    expect(eventoEmPalavras(e("entrega_email", "email", "enviado", { destinatarios: 2 }))).toEqual({ texto: "E-mail: enviado para 2 pessoas", tom: "ok" });
    for (const [tipo, canal, resultado] of [["entrega_whatsapp", "whatsapp", "simulado"], ["entrega_ignorada", "email", "nao_configurado"], ["entrega_ignorada", "whatsapp", "sem_telefone"],
      ["entrega_ignorada", "email", "sem_destinatario"], ["entrega_falhou", "whatsapp", "excecao: ReadTimeout"], ["entrega_falhou", "whatsapp", "destinatarios_indisponiveis"]] as const) {
      const { texto, tom } = eventoEmPalavras(e(tipo, canal, resultado));
      expect(tom, resultado).not.toBe("ok");
      expect(texto, resultado).toMatch(/não foi|ninguém/);
      expect(texto).not.toMatch(/_|excecao|Timeout/);
    }
  });
});
