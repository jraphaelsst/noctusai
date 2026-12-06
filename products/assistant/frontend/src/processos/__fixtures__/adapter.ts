/**
 * Test adapter of `ProcessosApi`: answers from JSON files shaped like the SW goldens (rev6 section 2) and RECORDS every write, so a
 * test can assert the body the screen built. No response is written by hand in a test. When the backend's `__goldens__/` land,
 * point the imports below at them (same names) and delete this directory's JSON.
 */
import type { ProcessosApi } from "../api";
import { ApiError } from "@noctusai/lib";
import catalogo from "./catalogo.json";
import comandoAceita from "./comando_aceita.json";
import comandoRegistrar from "./comando_registrar.json";
import equipe from "./equipe.json";
import euCorretor from "./eu_corretor.json";
import euDono from "./eu_dono.json";
import fichaAndamento from "./ficha_em_andamento.json";
import fichaRecebida from "./ficha_recebida.json";
import imoveis from "./imoveis.json";
import lista from "./lista.json";
import statusCorretor from "./status_corretor.json";

export const FX = { catalogo, comandoAceita, comandoRegistrar, equipe, euCorretor, euDono, fichaAndamento, fichaRecebida, imoveis, lista, statusCorretor };
export interface Chamada { tipo: "comando" | "registrar"; evento?: string; body: Record<string, unknown>; key: string }

export function recusa(status: number, body: unknown): ApiError {
  return new ApiError(status, "recusado", body);
}

export function golden(opts: { papel?: "dono" | "corretor"; over?: Partial<ProcessosApi> } = {}) {
  const chamadas: Chamada[] = [];
  let ficha: unknown = fichaRecebida; // like the server: after a command, reads return the new state
  const api = {
    eu: async () => (opts.papel === "corretor" ? euCorretor : euDono),
    catalogo: async () => catalogo,
    imoveis: async () => imoveis,
    equipe: async () => equipe,
    lista: async () => lista,
    ficha: async () => ficha as typeof fichaRecebida,
    status: async () => statusCorretor,
    historico: async () => [],
    comentarios: async () => [],
    documentos: async () => [],
    participantes: async () => [],
    minuta: async () => ({ estado: "em_redacao", vigente: null, versoes: [] }),
    financeiro: async () => { throw recusa(403, { code: "papel_insuficiente" }); },
    aliquota: async () => ({ aliquota_bps: null, competencia: null }),
    putAliquota: async () => ({ aliquota_bps: null, competencia: null }),
    visto: async () => ({ processo_id: fichaRecebida.processo_id, ultima_versao_vista: 3, nao_vistos: 0, nao_vistos_total: 0 }),
    registrar: async (body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "registrar", body, key }); return comandoRegistrar; },
    comando: async (_id: string, evento: string, body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "comando", evento, body, key }); ficha = comandoAceita.ficha; return comandoAceita; },
    novaVersaoContrato: async () => comandoAceita,
    putFinanceiro: async () => { throw recusa(403, { code: "papel_insuficiente" }); },
    uploadIniciar: async () => { throw new Error("n/a"); },
    uploadEnviar: async () => undefined,
    uploadConfirmar: async () => { throw new Error("n/a"); },
    documentoAcesso: async () => ({ url: "https://exemplo.invalido/x", expires_at: "2026-12-06T10:01:00Z" }),
    ...opts.over,
  } as unknown as ProcessosApi;
  return { api, chamadas };
}
