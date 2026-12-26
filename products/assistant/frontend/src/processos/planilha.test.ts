/**
 * The order of the Planilha (owner 2026-12-26): one process per row, the MOST ADVANCED stage first down to the earliest, the ended ones
 * after every running one. Inside a stage the sale with more stages done goes first; a tie keeps the server's order (nearest deadline).
 */
import { describe, expect, it } from "vitest";

import { diasDesde, ordenarPorAvanco, rankDaEtapa } from "./planilha";
import { golden } from "./testing/goldens";
import type { ProcessoItem, ProcessoItemCompleto } from "./types";

const modelo = golden("lista_staff").response.body.data[0] as ProcessoItemCompleto;
const linha = (id: string, codigo: string, feitas = 0): ProcessoItem =>
  ({ ...structuredClone(modelo), processo_id: id, status: { codigo, rotulo: codigo }, progresso: { ...modelo.progresso!, feitas } }) as ProcessoItem;
const ids = (xs: ProcessoItem[]) => xs.map((x) => x.processo_id);

describe("the Planilha order", () => {
  it("most advanced stage first, proposals after every running sale, ended last", () => {
    const itens = [linha("nova", "nova"), linha("doc", "documentos"), linha("fim", "concluida"), linha("reg", "registro"), linha("neg", "em_negociacao"), linha("enc", "encerramento"), linha("rec", "recusada"), linha("aval", "em_avaliacao"), linha("exp", "expirada")];
    expect(ids(ordenarPorAvanco(itens))).toEqual(["enc", "reg", "doc", "neg", "aval", "nova", "exp", "fim", "rec"]);
  });

  it("financiamento and escritura are the same level (one sale has one of the two); more stages done goes first; a tie keeps the server's order", () => {
    expect(rankDaEtapa("financiamento")).toBe(rankDaEtapa("escritura"));
    const itens = [linha("a", "escritura", 3), linha("b", "financiamento", 4), linha("c", "escritura", 3), linha("d", "sinal", 5)];
    expect(ids(ordenarPorAvanco(itens))).toEqual(["b", "a", "c", "d"]);
  });

  it("never changes the list it was given", () => {
    const itens = [linha("doc", "documentos"), linha("reg", "registro")];
    ordenarPorAvanco(itens);
    expect(ids(itens)).toEqual(["doc", "reg"]);
  });

  it("days since the last activity, by the org's calendar day", () => {
    expect(diasDesde("2026-12-20T15:00:00+00:00", new Date("2026-12-26T12:00:00Z"))).toBe(6);
    expect(diasDesde("2026-12-26T02:00:00+00:00", new Date("2026-12-26T12:00:00Z"))).toBe(1);   // 23h of the 25th in São Paulo
    expect(diasDesde(null, new Date())).toBeNull();
  });
});
