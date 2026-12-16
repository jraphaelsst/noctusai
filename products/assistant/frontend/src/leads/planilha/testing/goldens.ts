/**
 * Test adapter of `PlanilhaApi` that answers ONLY from the backend's goldens (`../__goldens__/*.json`, copies of
 * `products/social-wiring/projects/leads-relatorios-goldens`, written by the SW suite from the real router). Every write is RECORDED so a test
 * compares the body the screen built with the golden request.
 */
import { ApiError } from "@noctusai/lib";

import type { PlanilhaApi } from "../api";

interface Golden { request: { method: string; path: string; body: any }; response: { status: number; body: any } }
const arquivos = import.meta.glob("../__goldens__/*.json", { eager: true, import: "default" }) as Record<string, Golden>;
const porNome: Record<string, Golden> = Object.fromEntries(Object.entries(arquivos).map(([k, v]) => [k.replace(/^.*\//, "").replace(/\.json$/, ""), v]));

export const golden = (nome: string): Golden => {
  const g = porNome[nome];
  if (!g) throw new Error(`golden inexistente: ${nome}`);
  return structuredClone(g);
};
export const corpo = <T = any>(nome: string): T => golden(nome).response.body as T;
export const recusa = (nome: string): ApiError => new ApiError(golden(nome).response.status, "recusado", corpo(nome));

export interface Gravado { metodo: string; args: unknown[] }
/** `nomes`: which golden answers each read (defaults below); `over`: a method replaced whole (a refusal, a slow answer).
 * After a write the reads of the same data never answer again: what the screen shows from then on can only come from the write's own answer. */
export function adaptador({ nomes = {}, over = {} }: { nomes?: Partial<Record<"tabela" | "relatorios" | "relatorio" | "configuracao" | "canais" | "atendentes", string>>; over?: Partial<PlanilhaApi> } = {}) {
  const gravados: Gravado[] = [];
  const consultas: Parameters<PlanilhaApi["tabela"]>[0][] = [];
  let escreveu = false;
  const grava = <T,>(metodo: string, nome: string, ler: (b: any) => T) => async (...args: unknown[]): Promise<T> => { gravados.push({ metodo, args }); escreveu = true; return ler(corpo(nome)); };
  const le = <T,>(v: T): Promise<T> => (escreveu ? new Promise<T>(() => {}) : Promise.resolve(v));
  const dado = (b: any) => b.data;
  const api = {
    tabela: async (p: any) => { consultas.push(p); return le(corpo(nomes.tabela ?? "tabela_mes")); },
    opcoes: async () => le(corpo("opcoes").data),
    criar: grava("criar", "lead_novo", dado),
    editar: grava("editar", "lead_editado", dado),
    relatorios: async () => corpo(nomes.relatorios ?? "relatorios"),
    relatorio: async () => corpo(nomes.relatorio ?? "relatorio_mensal").data,
    gerar: grava("gerar", "relatorio_gerado", dado),
    exportar: async (...args: unknown[]) => { gravados.push({ metodo: "exportar", args }); return new Blob(["x"]); },
    configuracao: async () => le(corpo(nomes.configuracao ?? "configuracao_desligada")),
    salvarConfiguracao: grava("salvarConfiguracao", "configuracao_gravada", (b) => b),
    cadastro: async (qual: "canais" | "atendentes") => le(corpo(nomes[qual] ?? qual)),
    criarItem: grava("criarItem", "atendente_novo", dado),
    editarItem: grava("editarItem", "atendente_desligado", dado),
    criarApelido: grava("criarApelido", "apelido_de_atendente", (b) => ({ item: b.data, leads: b.leads_ligados })),
    tirarApelido: grava("tirarApelido", "apelido_de_canal_tirado", dado),
    ...over,
  } as unknown as PlanilhaApi;
  return { api, gravados, consultas };
}
