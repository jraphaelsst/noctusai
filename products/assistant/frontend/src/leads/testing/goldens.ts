/**
 * Test adapter of `PreVendaApi` that answers ONLY from the backend's goldens (`leads/__goldens__/*.json`, copied from
 * `products/social-wiring/projects/pre-venda-goldens`, written by the SW suite from the real router). No response is written by hand
 * here or in a test; a read with no golden is a 404. Every write is RECORDED so a test can compare the body the screen built with the
 * golden request. A command answers with its `cmd_<comando>` golden (the case after the command).
 */
import { ApiError } from "@noctusai/lib";

import type { PreVendaApi } from "../api";

interface Golden { request: { method: string; path: string; body: any }; response: { status: number; body: any } }
const arquivos = import.meta.glob("../__goldens__/*.json", { eager: true, import: "default" }) as Record<string, Golden>;
const porNome: Record<string, Golden> = Object.fromEntries(Object.entries(arquivos).map(([k, v]) => [k.replace(/^.*\//, "").replace(/\.json$/, ""), v]));

export const nomes = (prefixo: string): string[] => Object.keys(porNome).filter((n) => n.startsWith(prefixo)).sort();
export const golden = (nome: string): Golden => {
  const g = porNome[nome];
  if (!g) throw new Error(`golden inexistente: ${nome}`);
  return g;
};
export const dados = <T = any>(nome: string): T => golden(nome).response.body.data as T;
export const recusa = (nome: string): ApiError => new ApiError(golden(nome).response.status, "recusado", golden(nome).response.body);

export interface Chamada { id: string; comando: string; body: Record<string, unknown>; key: string }
/** A recorded lead-document upload: the metadata the screen built (compare with the `doc_upload_iniciar` golden request). */
export interface Envio { id: string; nome: string; envio: Record<string, unknown> }

export interface Opcoes {
  /** `ficha_*` golden served by `GET /{id}`. */
  ficha?: string;
  /** `eu_*` golden (default: the coordination). */
  eu?: string;
  /** Replace `papeis` of the `eu` answer (the roles are the server's; the lists/cases are still real goldens). */
  papeis?: string[];
  /** Replace `ativo` of the `eu` answer (the module off). */
  ativo?: boolean;
  /** `lista_*` golden served for each tab. */
  lista?: Partial<Record<"tarefas" | "todos" | "encerrados", string>>;
  /** `documentos_lead*` golden served by `GET /{id}/documentos` (default: `documentos_lead`). */
  documentos?: string;
  over?: Partial<PreVendaApi>;
}

const LISTA_PADRAO = { tarefas: "lista_tarefas_coordenacao", todos: "lista_busca", encerrados: "lista_encerrados" } as const;

export function adaptador(o: Opcoes = {}) {
  const chamadas: Chamada[] = [];
  const envios: Envio[] = [];
  let ficha: any = o.ficha ? dados(o.ficha) : null;
  let documentos: any = null;                                     // read lazily: only a documents test needs that golden
  const api = {
    eu: async () => ({ ...dados(o.eu ?? "eu_coordenacao"), ...(o.ativo === undefined ? {} : { ativo: o.ativo }), ...(o.papeis ? { papeis: o.papeis } : {}) }),
    configuracao: async () => dados("configuracao"),
    corretores: async () => dados("corretores"),
    lista: async (p: { aba: "tarefas" | "todos" | "encerrados" }) => golden(o.lista?.[p.aba] ?? LISTA_PADRAO[p.aba]).response.body,
    numeros: async () => dados("numeros"),
    caso: async () => { if (!ficha) throw new ApiError(404, "recusado", { code: "nao_encontrado", detail: "Atendimento não encontrado." }); return ficha; },
    comando: async (id: string, comando: string, body: Record<string, unknown>, key: string) => {
      chamadas.push({ id, comando, body, key });
      const g = porNome[`cmd_${comando}`];
      if (!g) throw new ApiError(404, "recusado", { code: "sem_golden", detail: `Sem golden para cmd_${comando}.` });
      ficha = g.response.body.data;
      return ficha;
    },
    documentos: async () => (documentos ??= dados(o.documentos ?? "documentos_lead")),
    enviarDocumento: async (id: string, file: File, envio: Record<string, unknown>) => {
      envios.push({ id, nome: file.name, envio });
      documentos = dados("documentos_lead_com_identidade");
      return dados("doc_confirmar");
    },
    documentoAcesso: async () => { throw new ApiError(404, "recusado", { code: "sem_golden", detail: "Sem golden para acesso." }); },
    ...o.over,
  } as unknown as PreVendaApi;
  return { api, chamadas, envios };
}
