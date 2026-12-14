/**
 * The Leads data seam: ONE interface (`PreVendaApi`) and its adapter over the assistant BFF (`/api/pre-venda/*`). Tests swap it with
 * `setPreVendaApi` for an adapter that answers from the SW goldens (`__goldens__/`); there is no hand-written fake. The browser never
 * sees SW credentials. Commands carry `Idempotency-Key` (a retry of the SAME action replays) and `expected_version` (409 on a stale one).
 */
import { api } from "@/lib/api";
import type { CasoLead, ConfiguracaoLead, Corretor, DocumentoLead, DocumentosLead, EnvioDocumentoLead, EuLead, ListaLeads, NumerosLead, ParamsLista,
  UploadInitLead } from "./types";

export interface PreVendaApi {
  eu(): Promise<EuLead>;
  configuracao(): Promise<ConfiguracaoLead>;
  corretores(): Promise<Corretor[]>;
  lista(p: ParamsLista): Promise<ListaLeads>;
  numeros(): Promise<NumerosLead>;
  caso(id: string): Promise<CasoLead>;
  comando(id: string, comando: string, body: Record<string, unknown>, key: string): Promise<CasoLead>;
  /** The lead's documents: the checklist per lead stage + the files. */
  documentos(id: string): Promise<DocumentosLead>;
  /** pending row -> bytes through the BFF (same mime, <= 50 MB) -> confirm (the server verifies the object, appends the event once). */
  enviarDocumento(id: string, file: File, envio: EnvioDocumentoLead, keys: { iniciar: string; confirmar: string }): Promise<DocumentoLead>;
  documentoAcesso(id: string, documentoId: string): Promise<{ url: string; expires_at: string; nome?: string }>;
}

const BASE = "/api/pre-venda";
const clean = <T extends Record<string, unknown>>(o: T): Record<string, unknown> =>
  Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== ""));

export class HttpPreVendaApi implements PreVendaApi {
  private data = async <T>(path: string, params?: Record<string, unknown>): Promise<T> => (await api.get<{ data: T }>(`${BASE}${path}`, params)).data;

  eu = () => this.data<EuLead>("/eu");
  configuracao = () => this.data<ConfiguracaoLead>("/configuracao");
  corretores = () => this.data<Corretor[]>("/corretores");
  lista = (p: ParamsLista) =>
    api.get<ListaLeads>(`${BASE}/`, clean({ aba: p.aba, q: p.q.trim(), situacao: p.situacao, corretor: p.corretor, limit: p.limite }));
  numeros = () => this.data<NumerosLead>("/numeros");
  caso = (id: string) => this.data<CasoLead>(`/${id}`);
  comando = async (id: string, comando: string, body: Record<string, unknown>, key: string) =>
    (await api.post<{ data: CasoLead }>(`${BASE}/${id}/comandos/${comando}`, body, { headers: { "Idempotency-Key": key } })).data;
  documentos = (id: string) => this.data<DocumentosLead>(`/${id}/documentos`);
  enviarDocumento = async (id: string, file: File, envio: EnvioDocumentoLead, keys: { iniciar: string; confirmar: string }) => {
    const mime = file.type || "application/octet-stream";
    const init = (await api.post<{ data: UploadInitLead }>(`${BASE}/${id}/documentos/uploads`, { ...envio, nome: file.name, mime, tamanho_bytes: file.size },
      { headers: { "Idempotency-Key": keys.iniciar } })).data;
    const putRaw = api.putRaw;
    if (!putRaw) throw new Error("api.putRaw indisponível");
    await putRaw.call(api, `${BASE}/${id}/documentos/${init.documento_id}/conteudo`, file, { contentType: init.upload.content_type });
    return (await api.post<{ data: DocumentoLead }>(`${BASE}/${id}/documentos/${init.documento_id}/confirmar`, {}, { headers: { "Idempotency-Key": keys.confirmar } })).data;
  };
  documentoAcesso = async (id: string, documentoId: string) =>
    (await api.post<{ data: { url: string; expires_at: string; nome?: string } }>(`${BASE}/${id}/documentos/${documentoId}/acesso`, {})).data;
}

let current: PreVendaApi | null = null;
export const getPreVendaApi = (): PreVendaApi => (current ??= new HttpPreVendaApi());
/** Test seam: swap the adapter (a golden-backed one); `null` restores the real one. */
export const setPreVendaApi = (next: PreVendaApi | null): void => { current = next; };
