/**
 * The processos data seam: ONE interface (`ProcessosApi`), a Real adapter over the assistant BFF (`/api/processos/*`) and a
 * Fake (`./fake`) behind a factory -- so screens and tests never know which one they talk to, and the UI was built against
 * the contract before the SW side existed. The browser never sees SW credentials: it only calls this product's BFF.
 *
 * Commands carry an `Idempotency-Key` (a retry of the SAME user action reuses its key => replay, never a duplicate event)
 * and `expected_version` (optimistic concurrency, 409 `versao_desatualizada`).
 */
import { api } from "@/lib/api";
import { FakeProcessosApi } from "./fake";
import type {
  ApontamentosResposta, Catalogo, ComandoResposta, Comentario, Aliquota, Documento, Financeiro, HistoricoItem, Imovel, Lista, ListaParams,
  Membro, Minuta, MinutaComparacao, MinutaVersao, Participante, ProcessoFicha, ProcessoStatus, ResumoDiario, TipoAviso, UploadInit,
} from "./types";

export interface VistoResposta {
  processo_id: string;
  ultima_versao_vista: number;
  nao_vistos: number;
  nao_vistos_total: number;
}
export interface UploadBody {
  parte: Documento["parte"];
  tipo: Documento["tipo"];
  nome: string;
  mime: string;
  tamanho_bytes: number;
  categoria?: string;
  /** Ties the file to a track step as its evidence (D26), e.g. `{trilha: "sinal", evidencia: "sinal_comprovante"}`. */
  trilha?: string;
  subetapa?: string;
  evidencia?: "sinal_comprovante" | "laudo" | "contrato_banco" | "itbi_comprovante" | "matricula" | "outro";
}

export interface ProcessosApi {
  readonly fake: boolean;
  catalogo(): Promise<Catalogo>;
  imoveis(q: string): Promise<Imovel[]>;
  equipe(): Promise<Membro[]>;
  lista(p: ListaParams): Promise<Lista>;
  ficha(id: string): Promise<ProcessoFicha>;
  status(id: string): Promise<ProcessoStatus>;
  historico(id: string): Promise<HistoricoItem[]>;
  comentarios(id: string): Promise<Comentario[]>;
  documentos(id: string): Promise<Documento[]>;
  participantes(id: string): Promise<Participante[]>;
  minuta(id: string): Promise<Minuta>;
  minutaVersoes(id: string): Promise<MinutaVersao[]>;
  minutaComparar(id: string, de: number, para: number): Promise<MinutaComparacao>;
  apontamentos(id: string): Promise<ApontamentosResposta>;
  financeiro(id: string): Promise<Financeiro>;
  aliquota(): Promise<Aliquota>;
  putAliquota(aliquotaBps: number, key: string): Promise<Aliquota>;
  visto(id: string): Promise<VistoResposta>;
  registrar(body: Record<string, unknown>, key: string): Promise<ComandoResposta>;
  comando(id: string, evento: string, body: Record<string, unknown>, key: string): Promise<ComandoResposta>;
  minutaComando(id: string, evento: string, body: Record<string, unknown>, key: string): Promise<ComandoResposta>;
  putFinanceiro(id: string, body: Record<string, unknown>, key: string): Promise<Financeiro>;
  avisos(): Promise<TipoAviso[]>;
  putAvisos(silenciados: string[]): Promise<TipoAviso[]>;
  resumoDiario(): Promise<ResumoDiario>;
  putResumoDiario(body: { horario: string; ativo: boolean }): Promise<ResumoDiario>;
  uploadIniciar(id: string, body: UploadBody, key: string): Promise<UploadInit>;
  uploadEnviar(id: string, init: UploadInit, file: Blob): Promise<void>;
  uploadConfirmar(id: string, documentoId: string, key: string): Promise<Documento>;
  documentoAcesso(id: string, documentoId: string): Promise<{ url: string; expires_at: string; nome?: string }>;
  minutaPdf(id: string, versaoN: number): Promise<{ url: string; expires_at: string; nome_arquivo: string }>;
}

const BASE = "/api/processos";
const idem = (key: string) => ({ headers: { "Idempotency-Key": key } });
const clean = <T extends Record<string, unknown>>(o: T): Record<string, unknown> =>
  Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== ""));

export class HttpProcessosApi implements ProcessosApi {
  readonly fake = false;
  private get = async <T>(path: string, params?: Record<string, unknown>): Promise<T> => api.get(`${BASE}${path}`, params);
  private data = async <T>(path: string, params?: Record<string, unknown>): Promise<T> => (await this.get<{ data: T }>(path, params)).data;

  catalogo = () => this.data<Catalogo>("/catalogo");
  imoveis = (q: string) => this.data<Imovel[]>("/imoveis", { q, limit: 20 });
  equipe = () => this.data<Membro[]>("/equipe");
  lista = (p: ListaParams) =>
    this.get<Lista>("/", clean({ filtro: p.filtro === "todos" ? undefined : p.filtro, etapa: p.etapa, corretor: p.corretor, q: p.q.trim(), cursor: p.cursor, limit: 30 }));
  ficha = (id: string) => this.data<ProcessoFicha>(`/${id}`);
  status = (id: string) => this.data<ProcessoStatus>(`/${id}/status`);
  historico = (id: string) => this.data<HistoricoItem[]>(`/${id}/historico`, { limit: 100 });
  comentarios = (id: string) => this.data<Comentario[]>(`/${id}/comentarios`, { limit: 100 });
  documentos = (id: string) => this.data<Documento[]>(`/${id}/documentos`);
  participantes = (id: string) => this.data<Participante[]>(`/${id}/participantes`);
  minuta = (id: string) => this.data<Minuta>(`/${id}/minuta`);
  minutaVersoes = (id: string) => this.data<MinutaVersao[]>(`/${id}/minuta/versoes`);
  minutaComparar = (id: string, de: number, para: number) => this.data<MinutaComparacao>(`/${id}/minuta/comparar`, { de, para });
  apontamentos = (id: string) => this.get<ApontamentosResposta>(`/${id}/minuta/apontamentos`, { estado: "todos" });
  financeiro = (id: string) => this.data<Financeiro>(`/${id}/financeiro`);
  aliquota = () => this.data<Aliquota>("/financeiro/aliquota");
  putAliquota = async (aliquotaBps: number, key: string) =>
    (await api.put<{ data: Aliquota }>(`${BASE}/financeiro/aliquota`, { aliquota_bps: aliquotaBps }, idem(key))).data;
  visto = async (id: string) => (await api.post<{ data: VistoResposta }>(`${BASE}/${id}/visto`, {})).data;
  registrar = async (body: Record<string, unknown>, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/`, body, idem(key))).data;
  comando = async (id: string, evento: string, body: Record<string, unknown>, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/${id}/comandos/${evento}`, body, idem(key))).data;
  minutaComando = async (id: string, evento: string, body: Record<string, unknown>, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/${id}/minuta/comandos/${evento}`, body, idem(key))).data;
  putFinanceiro = async (id: string, body: Record<string, unknown>, key: string) =>
    (await api.put<{ data: Financeiro }>(`${BASE}/${id}/financeiro`, body, idem(key))).data;
  avisos = async () => (await this.data<{ tipos: TipoAviso[] }>("/avisos/preferencias")).tipos;
  putAvisos = async (silenciados: string[]) => (await api.put<{ data: { tipos: TipoAviso[] } }>(`${BASE}/avisos/preferencias`, { silenciados })).data.tipos;
  resumoDiario = () => this.data<ResumoDiario>("/avisos/resumo-diario");
  putResumoDiario = async (body: { horario: string; ativo: boolean }) =>
    (await api.put<{ data: ResumoDiario }>(`${BASE}/avisos/resumo-diario`, body)).data;
  uploadIniciar = async (id: string, body: UploadBody, key: string) =>
    (await api.post<{ data: UploadInit }>(`${BASE}/${id}/documentos/uploads`, body, idem(key))).data;
  uploadEnviar = async (id: string, init: UploadInit, file: Blob) => {
    // The bytes go through the BFF (the storage seam has no signed-upload verb): raw body, the SAME mime declared at init
    // (SW refuses a mismatch), refused above 50 MB. The browser never sees SW or storage.
    const putRaw = api.putRaw;
    if (!putRaw) throw new Error("api.putRaw indisponível");
    await putRaw.call(api, `${BASE}/${id}/documentos/${init.documento_id}/conteudo`, file, { contentType: init.upload.content_type });
  };
  uploadConfirmar = async (id: string, documentoId: string, key: string) =>
    (await api.post<{ data: Documento }>(`${BASE}/${id}/documentos/${documentoId}/confirmar`, {}, idem(key))).data;
  documentoAcesso = async (id: string, documentoId: string) =>
    (await api.post<{ data: { url: string; expires_at: string; nome?: string } }>(`${BASE}/${id}/documentos/${documentoId}/acesso`, {})).data;
  minutaPdf = async (id: string, versaoN: number) =>
    (await api.post<{ data: { url: string; expires_at: string; nome_arquivo: string } }>(`${BASE}/${id}/minuta/versoes/${versaoN}/pdf`, {})).data;
}

let current: ProcessosApi | null = null;

/** The factory: the Fake when the build says so (`VITE_PROCESSOS_FAKE=1`, local demo), the BFF otherwise. */
export function createProcessosApi(): ProcessosApi {
  return import.meta.env.VITE_PROCESSOS_FAKE === "1" ? new FakeProcessosApi() : new HttpProcessosApi();
}

export function getProcessosApi(): ProcessosApi {
  if (!current) current = createProcessosApi();
  return current;
}

/** Test/demo seam: swap the implementation. */
export function setProcessosApi(next: ProcessosApi | null): void {
  current = next;
}

export const newKey = (): string =>
  typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `k-${Date.now()}-${Math.random().toString(16).slice(2)}`;
