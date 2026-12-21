/**
 * The processos data seam: ONE interface (`ProcessosApi`) and its adapter over the assistant BFF (`/api/processos/*`). Tests
 * swap it with `setProcessosApi` for an adapter that answers from the SW goldens (`__goldens__/`); there is no hand-written fake.
 * The browser never sees SW credentials: it only calls this product's BFF.
 *
 * Commands carry an `Idempotency-Key` (a retry of the SAME user action reuses its key => replay, never a duplicate event)
 * and `expected_version` (optimistic concurrency, 409 `versao_desatualizada`).
 */
import { api } from "@/lib/api";
import type {
  Catalogo, ColetaDocumentos, ComandoResposta, Comentario, Aliquota, DadosDasPartes, Documento, Eu, ExtracaoDocumento, Financeiro, HistoricoItem, Imovel, Lista,
  ListaParams, Membro, Metricas, Minuta, OrigemDocumento, Parceira, PeriodoPainel, Participante, ProcessoFicha, ProcessoStatus, ProntidaoMinuta, UploadInit,
  AtendimentosDaVenda, DocumentosDoAtendimento, CandidatoLead, CertidaoSolta, DocumentosDosLeads, PartesLeads, EnvolvidosDaVenda, CandidatoEmpresa,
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
/** A checklist document (`categoria` set) also says who should have collected it, who handed it over and how (required type). */
export type UploadDocumentoBody = UploadBody & Partial<OrigemDocumento>;

export interface MarcaDocumentoBody { categoria: string; parte: Documento["parte"]; situacao: "recebido" | "nao_se_aplica" | "falta" }

export interface ProcessosApi {
  eu(): Promise<Eu>;
  catalogo(): Promise<Catalogo>;
  imoveis(q: string): Promise<Imovel[]>;
  cadastrarImovel(body: Record<string, unknown>, key: string): Promise<Imovel>;
  /** The org's partner agencies (the select of "Imóvel de parceiro"). */
  parceiras(): Promise<Parceira[]>;
  /** Adds a partner by name; the same name (any case/accents) answers the existing one (`criada: false`). */
  cadastrarParceira(nome: string, key: string): Promise<Parceira & { criada: boolean }>;
  equipe(): Promise<Membro[]>;
  lista(p: ListaParams): Promise<Lista>;
  ficha(id: string): Promise<ProcessoFicha>;
  status(id: string): Promise<ProcessoStatus>;
  historico(id: string): Promise<HistoricoItem[]>;
  comentarios(id: string): Promise<Comentario[]>;
  documentos(id: string): Promise<Documento[]>;
  participantes(id: string): Promise<Participante[]>;
  minuta(id: string): Promise<Minuta>;
  financeiro(id: string): Promise<Financeiro>;
  aliquota(): Promise<Aliquota>;
  /** Dashboard of the owner/admin (rev8). */
  metricas(periodo: PeriodoPainel): Promise<Metricas>;
  putAliquota(aliquotaBps: number, key: string): Promise<Aliquota>;
  visto(id: string): Promise<VistoResposta>;
  registrar(body: Record<string, unknown>, key: string): Promise<ComandoResposta>;
  comando(id: string, evento: string, body: Record<string, unknown>, key: string): Promise<ComandoResposta>;
  /** Creates contract version n from an uploaded, confirmed file. */
  novaVersaoContrato(id: string, body: { documento_id: string; expected_version?: number }, key: string): Promise<ComandoResposta>;
  putFinanceiro(id: string, body: Record<string, unknown>, key: string): Promise<Financeiro>;
  uploadIniciar(id: string, body: UploadDocumentoBody, key: string): Promise<UploadInit>;
  /** The roster, this case's broker on it and the channels: what the upload form asks. */
  coletaDocumentos(id: string): Promise<ColetaDocumentos>;
  marcarDocumento(id: string, body: MarcaDocumentoBody, key: string): Promise<MarcaDocumentoBody>;
  uploadEnviar(id: string, init: UploadInit, file: Blob): Promise<void>;
  uploadConfirmar(id: string, documentoId: string, key: string): Promise<Documento>;
  documentoAcesso(id: string, documentoId: string): Promise<{ url: string; expires_at: string; nome?: string }>;
  /** What was read off ONE document (the reading starts by itself when the file is confirmed). */
  extracaoDocumento(id: string, documentoId: string): Promise<ExtracaoDocumento>;
  /** Read the document again (a failed or doubtful reading); the previous reading stays recorded. */
  lerDocumentoDeNovo(id: string, documentoId: string, key: string): Promise<{ documento_id: string; extracao_id: string; situacao: string }>;
  dadosDasPartes(id: string): Promise<DadosDasPartes>;
  /** The team vouches for a party's fields: kept as read, corrected or typed. A correction never erases the reading. */
  confirmarDadosParte(id: string, parte: "comprador" | "vendedor", body: ConfirmarDadosBody, key: string): Promise<{ confirmacao_id: string }>;
  prontidaoMinuta(id: string): Promise<ProntidaoMinuta>;
  /** The linked atendimento and the ones the team may pick; `q` (3+ letters) searches the whole org by the client's name. */
  atendimentosDaVenda(id: string, q: string): Promise<AtendimentosDaVenda>;
  documentosDoAtendimento(id: string): Promise<DocumentosDoAtendimento>;
  /** Each side's SW people (masked) and the proposal's person as a suggestion. */
  partesLeads(id: string): Promise<PartesLeads>;
  /** Up to 10 people of the org by name, phone, e-mail, CPF or RG (3+ characters), masked. */
  buscarLeads(id: string, q: string): Promise<{ candidatos: CandidatoLead[] }>;
  documentosDosLeads(id: string): Promise<DocumentosDosLeads>;
  /** Nobody found: creates the person IN Social Wiring (a manual lead about the sale's property) and answers it, masked. */
  cadastrarLead(id: string, body: { nome: string; telefone?: string; email?: string }, key: string): Promise<CandidatoLead>;
  certidoesSoltas(id: string): Promise<{ consultas: CertidaoSolta[] }>;
  /** Everyone of the sale with their role, the qualification warnings and the spouses seen in other sales (a suggestion). */
  envolvidos(id: string): Promise<EnvolvidosDaVenda>;
  /** Up to 10 companies of the org by razão social, nome fantasia or CNPJ (3+ characters). */
  buscarEmpresas(id: string, q: string): Promise<{ candidatos: CandidatoEmpresa[] }>;
  /** No company found: creates it IN Social Wiring by a valid CNPJ (an existing CNPJ answers that company). */
  cadastrarEmpresa(id: string, body: { cnpj: string; razao_social: string }, key: string): Promise<CandidatoEmpresa>;
  vincularCertidaoSolta(id: string, consultaId: string, clienteId: string, key: string): Promise<{ consulta_id: string; cliente_id: string }>;
  /** A short-lived link to one file SW holds for a person linked to this sale. */
  documentoDoLeadAcesso(id: string, origem: "cliente" | "certidao" | "imovel", documentoId: string): Promise<{ url: string; expires_at: string | null }>;
  /** Generates the next contract version from the case's confirmed data; 422 `dados_faltando` lists what is missing. */
  gerarMinuta(id: string, body: { expected_version: number }, key: string): Promise<ComandoResposta>;
}

export interface ConfirmarDadosBody { extracao_id?: string | null; campos: Record<string, string | null> }

const BASE = "/api/processos";
const idem = (key: string) => ({ headers: { "Idempotency-Key": key } });
const clean = <T extends Record<string, unknown>>(o: T): Record<string, unknown> =>
  Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== ""));

export class HttpProcessosApi implements ProcessosApi {
  private get = async <T>(path: string, params?: Record<string, unknown>): Promise<T> => api.get(`${BASE}${path}`, params);
  private data = async <T>(path: string, params?: Record<string, unknown>): Promise<T> => (await this.get<{ data: T }>(path, params)).data;

  eu = () => this.data<Eu>("/eu");
  catalogo = () => this.data<Catalogo>("/catalogo");
  imoveis = (q: string) => this.data<Imovel[]>("/imoveis", { q, limit: 20 });
  cadastrarImovel = async (body: Record<string, unknown>, key: string) => (await api.post<{ data: Imovel }>(`${BASE}/imoveis/manuais`, body, idem(key))).data;
  parceiras = () => this.data<Parceira[]>("/parceiras");
  cadastrarParceira = async (nome: string, key: string) => (await api.post<{ data: Parceira & { criada: boolean } }>(`${BASE}/parceiras`, { nome }, idem(key))).data;
  equipe = () => this.data<Membro[]>("/equipe");
  lista = (p: ListaParams) =>
    this.get<Lista>("/", clean({ filtro: p.filtro === "comigo" ? "comigo" : undefined, situacao: p.filtro === "todos" ? "todos" : p.filtro === "encerrados" ? "encerrados" : undefined, q: p.q.trim(), limit: p.limite }));
  ficha = (id: string) => this.data<ProcessoFicha>(`/${id}`);
  status = (id: string) => this.data<ProcessoStatus>(`/${id}/status`);
  historico = (id: string) => this.data<HistoricoItem[]>(`/${id}/historico`, { limit: 100 });
  comentarios = (id: string) => this.data<Comentario[]>(`/${id}/comentarios`, { limit: 100 });
  documentos = (id: string) => this.data<Documento[]>(`/${id}/documentos`);
  participantes = (id: string) => this.data<Participante[]>(`/${id}/participantes`);
  minuta = (id: string) => this.data<Minuta>(`/${id}/minuta`);
  financeiro = (id: string) => this.data<Financeiro>(`/${id}/financeiro`);
  aliquota = () => this.data<Aliquota>("/financeiro/aliquota");
  metricas = (periodo: PeriodoPainel) => this.data<Metricas>("/metricas", { periodo });
  putAliquota = async (aliquotaBps: number, key: string) =>
    (await api.put<{ data: Aliquota }>(`${BASE}/financeiro/aliquota`, { aliquota_bps: aliquotaBps }, idem(key))).data;
  visto = async (id: string) => (await api.post<{ data: VistoResposta }>(`${BASE}/${id}/visto`, {})).data;
  registrar = async (body: Record<string, unknown>, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/`, body, idem(key))).data;
  comando = async (id: string, evento: string, body: Record<string, unknown>, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/${id}/comandos/${evento}`, body, idem(key))).data;
  novaVersaoContrato = async (id: string, body: { documento_id: string; expected_version?: number }, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/${id}/minuta/versoes`, body, idem(key))).data;
  putFinanceiro = async (id: string, body: Record<string, unknown>, key: string) =>
    (await api.put<{ data: Financeiro }>(`${BASE}/${id}/financeiro`, body, idem(key))).data;
  coletaDocumentos = (id: string) => this.data<ColetaDocumentos>(`/${id}/documentos/coleta`);
  uploadIniciar = async (id: string, body: UploadDocumentoBody, key: string) =>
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
  marcarDocumento = async (id: string, body: MarcaDocumentoBody, key: string) =>
    (await api.post<{ data: MarcaDocumentoBody }>(`${BASE}/${id}/documentos/marcas`, body, idem(key))).data;
  documentoAcesso = async (id: string, documentoId: string) =>
    (await api.post<{ data: { url: string; expires_at: string; nome?: string } }>(`${BASE}/${id}/documentos/${documentoId}/acesso`, {})).data;
  extracaoDocumento = (id: string, documentoId: string) => this.data<ExtracaoDocumento>(`/${id}/documentos/${documentoId}/extracao`);
  lerDocumentoDeNovo = async (id: string, documentoId: string, key: string) =>
    (await api.post<{ data: { documento_id: string; extracao_id: string; situacao: string } }>(`${BASE}/${id}/documentos/${documentoId}/extracao`, {}, idem(key))).data;
  dadosDasPartes = (id: string) => this.data<DadosDasPartes>(`/${id}/partes/dados`);
  confirmarDadosParte = async (id: string, parte: "comprador" | "vendedor", body: ConfirmarDadosBody, key: string) =>
    (await api.post<{ data: { confirmacao_id: string } }>(`${BASE}/${id}/partes/${parte}/dados`, body, idem(key))).data;
  prontidaoMinuta = (id: string) => this.data<ProntidaoMinuta>(`/${id}/minuta/prontidao`);
  atendimentosDaVenda = (id: string, q: string) => this.data<AtendimentosDaVenda>(`/${id}/atendimentos`, clean({ q }));
  documentosDoAtendimento = (id: string) => this.data<DocumentosDoAtendimento>(`/${id}/documentos-do-atendimento`);
  partesLeads = (id: string) => this.data<PartesLeads>(`/${id}/partes/leads`);
  buscarLeads = (id: string, q: string) => this.data<{ candidatos: CandidatoLead[] }>(`/${id}/partes/leads/busca`, clean({ q }));
  documentosDosLeads = (id: string) => this.data<DocumentosDosLeads>(`/${id}/documentos-dos-leads`);
  cadastrarLead = async (id: string, body: { nome: string; telefone?: string; email?: string }, key: string) =>
    (await api.post<{ data: CandidatoLead }>(`${BASE}/${id}/partes/leads/cadastro`, body, idem(key))).data;
  certidoesSoltas = (id: string) => this.data<{ consultas: CertidaoSolta[] }>(`/${id}/partes/leads/certidoes-soltas`);
  envolvidos = (id: string) => this.data<EnvolvidosDaVenda>(`/${id}/partes/envolvidos`);
  buscarEmpresas = (id: string, q: string) => this.data<{ candidatos: CandidatoEmpresa[] }>(`/${id}/partes/empresas/busca`, clean({ q }));
  cadastrarEmpresa = async (id: string, body: { cnpj: string; razao_social: string }, key: string) =>
    (await api.post<{ data: CandidatoEmpresa }>(`${BASE}/${id}/partes/empresas/cadastro`, body, idem(key))).data;
  vincularCertidaoSolta = async (id: string, consultaId: string, clienteId: string, key: string) =>
    (await api.post<{ data: { consulta_id: string; cliente_id: string } }>(`${BASE}/${id}/partes/leads/certidoes-soltas/${consultaId}/vincular`, { cliente_id: clienteId }, idem(key))).data;
  documentoDoLeadAcesso = async (id: string, origem: "cliente" | "certidao" | "imovel", documentoId: string) =>
    (await api.post<{ data: { url: string; expires_at: string | null } }>(`${BASE}/${id}/documentos-dos-leads/${origem}/${documentoId}/acesso`, {})).data;
  gerarMinuta = async (id: string, body: { expected_version: number }, key: string) =>
    (await api.post<{ data: ComandoResposta }>(`${BASE}/${id}/minuta/gerar`, body, idem(key))).data;
}

let current: ProcessosApi | null = null;

export function getProcessosApi(): ProcessosApi {
  if (!current) current = new HttpProcessosApi();
  return current;
}

/** Test seam: swap the adapter (a golden-backed one); `null` restores the real one. */
export function setProcessosApi(next: ProcessosApi | null): void {
  current = next;
}

export const newKey = (): string =>
  typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `k-${Date.now()}-${Math.random().toString(16).slice(2)}`;
