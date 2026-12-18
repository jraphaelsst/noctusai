/**
 * Test adapter of `ProcessosApi` that answers ONLY from the backend's goldens (`processos/__goldens__/*.json`, written by the SW
 * test-suite from the real router). No response is written by hand here or in a test; a read with no golden is a 404 recusa.
 * Every write is RECORDED so a test can compare the body the screen built with the golden request.
 */
import { ApiError } from "@noctusai/lib";

import type { ProcessosApi } from "../api";
import { usarRelogioDosGoldens } from "./relogio";

// By construction: a file that reads a golden lives on the goldens' day (their dates are relative to the SW suite's fixed CLOCK), so no
// date-bound golden test rots on the real calendar. Hooks registered here attach to the importing test file (vitest isolates per file).
usarRelogioDosGoldens();

interface Golden { request: { method: string; path: string; body: unknown }; response: { status: number; body: any } }
const arquivos = import.meta.glob("../__goldens__/*.json", { eager: true, import: "default" }) as Record<string, Golden>;
const porNome: Record<string, Golden> = Object.fromEntries(Object.entries(arquivos).map(([k, v]) => [k.replace(/^.*\//, "").replace(/\.json$/, ""), v]));

export const nomes = (prefixo: string): string[] => Object.keys(porNome).filter((n) => n.startsWith(prefixo)).sort();
export const todos = (): string[] => Object.keys(porNome).sort();
export const golden = (nome: string): Golden => {
  const g = porNome[nome];
  if (!g) throw new Error(`golden inexistente: ${nome}`);
  return g;
};
export const dados = <T = any>(nome: string): T => golden(nome).response.body.data as T;

export interface Chamada { tipo: "comando" | "registrar" | "versao" | "upload" | "dados" | "gerar" | "cadastro" | "cadastro_empresa" | "certidao"; evento?: string; id?: string; body: Record<string, unknown>; key: string }

export function recusa(status: number, body: unknown): ApiError {
  return new ApiError(status, "recusado", body);
}
const faltaGolden = (o: string) => recusa(404, { code: "sem_golden", detail: `Sem golden para ${o}.` });

export interface Opcoes {
  /** `ficha_*` golden served by `GET /{id}` (default `ficha_recebida`). */
  ficha?: string;
  /** `status_*` golden served by `GET /{id}/status`. */
  status?: string;
  papel?: "dono" | "corretor";
  /** Replace single calls (an error golden, a slow call...). */
  over?: Partial<ProcessosApi>;
}

export function adaptador(o: Opcoes = {}) {
  const chamadas: Chamada[] = [];
  const corretor = o.papel === "corretor";
  let ficha: any = o.ficha ? dados(o.ficha) : null;
  let status: any = o.status ? dados(o.status) : null;
  const lido = <T,>(nome: string): T => dados<T>(nome);
  const resp = (evento: string) => {
    const g = porNome[`cmd_${evento}`];
    if (!g) throw faltaGolden(`cmd_${evento}`);
    const d = g.response.body.data;
    if (d.ficha) ficha = d.ficha;
    if (d.status) status = d.status;
    return d;
  };
  const api = {
    eu: async () => lido(corretor ? "eu_corretor" : "eu"),
    catalogo: async () => lido(corretor ? "catalogo_corretor" : "catalogo"),
    imoveis: async () => lido("imoveis"),
    equipe: async () => lido("equipe"),
    lista: async (p: { filtro: string }) => golden(corretor ? "lista_corretor" : p.filtro === "encerrados" ? "lista_encerrados" : "lista_staff").response.body,
    ficha: async () => { if (!ficha) throw faltaGolden("ficha"); return ficha; },
    status: async () => { if (!status) throw faltaGolden("status"); return status; },
    historico: async () => lido("historico"),
    comentarios: async () => lido("comentarios"),
    documentos: async () => lido("documentos"),
    participantes: async () => lido("participantes"),
    minuta: async () => lido("minuta"),
    financeiro: async () => (corretor ? Promise.reject(recusa(403, golden("err_papel_insuficiente").response.body)) : lido("financeiro")),
    aliquota: async () => { throw faltaGolden("GET /financeiro/aliquota"); },
    metricas: async () => { throw faltaGolden("GET /metricas"); },
    putAliquota: async () => { throw faltaGolden("PUT /financeiro/aliquota"); },
    visto: async () => ({ processo_id: ficha?.processo_id ?? "", ultima_versao_vista: ficha?.versao ?? 0, nao_vistos: 0, nao_vistos_total: 0 }),
    registrar: async (body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "registrar", body, key }); return resp("proposta_registrada"); },
    comando: async (id: string, evento: string, body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "comando", evento, id, body, key }); return resp(evento); },
    novaVersaoContrato: async (id: string, body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "versao", id, body, key }); return resp("minuta_enviada_para_aprovacao"); },
    putFinanceiro: async () => lido("financeiro_gravado"),
    // No upload golden exists (the SW suite drives uploads through its own helper); the answer below only carries what `UploadInit` types.
    uploadIniciar: async (id: string, body: { nome: string }) => (chamadas.push({ tipo: "upload", id, body: body as unknown as Record<string, unknown>, key: "" }), { documento_id: "00000000-0000-4000-8000-0000000000aa", estado: "pendente", upload: { method: "PUT", path: "/x", content_type: "application/pdf", expires_at: "2026-12-06T10:00:00Z" } }),
    uploadEnviar: async () => undefined,
    coletaDocumentos: async () => lido("documentos_coleta"),
    uploadConfirmar: async () => lido("documentos")[0],
    documentoAcesso: async () => { throw faltaGolden("acesso ao documento"); },
    extracaoDocumento: async () => lido("doc_extracao"),
    lerDocumentoDeNovo: async () => { throw faltaGolden("POST /documentos/{id}/extracao"); },
    dadosDasPartes: async () => lido("partes_dados"),
    confirmarDadosParte: async (id: string, parte: string, body: Record<string, unknown>, key: string) => {
      chamadas.push({ tipo: "dados", id, evento: parte, body, key });
      return lido("partes_dados_confirmar");
    },
    prontidaoMinuta: async () => lido("minuta_prontidao"),
    atendimentosDaVenda: async () => lido("atendimentos_sem_vinculo"),
    documentosDoAtendimento: async () => lido("documentos_do_atendimento_sem_vinculo"),
    partesLeads: async () => lido("partes_leads_vazio"),
    buscarLeads: async () => lido("partes_leads_busca"),
    documentosDosLeads: async () => lido("documentos_dos_leads_sem_vinculo"),
    documentoDoLeadAcesso: async () => { throw faltaGolden("acesso ao documento do lead"); },
    cadastrarLead: async (id: string, body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "cadastro", id, body, key }); return lido("partes_leads_cadastro"); },
    certidoesSoltas: async () => ({ consultas: [] }),
    envolvidos: async () => lido("partes_envolvidos_vazio"),
    buscarEmpresas: async () => lido("partes_empresas_busca"),
    cadastrarEmpresa: async (id: string, body: Record<string, unknown>, key: string) => { chamadas.push({ tipo: "cadastro_empresa", id, body, key }); return lido("partes_empresas_cadastro"); },
    vincularCertidaoSolta: async (id: string, consulta: string, cliente: string, key: string) => {
      chamadas.push({ tipo: "certidao", id, body: { consulta_id: consulta, cliente_id: cliente }, key });
      return lido("certidao_solta_vinculada");
    },
    gerarMinuta: async (id: string, body: Record<string, unknown>, key: string) => {
      chamadas.push({ tipo: "gerar", id, body, key });
      const g = golden("err_dados_faltando");
      throw recusa(g.response.status, g.response.body);
    },
    ...o.over,
  } as unknown as ProcessosApi;
  return { api, chamadas };
}
