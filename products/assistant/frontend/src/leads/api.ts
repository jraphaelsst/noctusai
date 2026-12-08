/**
 * The Leads data seam: ONE interface (`PreVendaApi`) and its adapter over the assistant BFF (`/api/pre-venda/*`). Tests swap it with
 * `setPreVendaApi` for an adapter that answers from the SW goldens (`__goldens__/`); there is no hand-written fake. The browser never
 * sees SW credentials. Commands carry `Idempotency-Key` (a retry of the SAME action replays) and `expected_version` (409 on a stale one).
 */
import { api } from "@/lib/api";
import type { CasoLead, ConfiguracaoLead, Corretor, EuLead, ListaLeads, NumerosLead, ParamsLista } from "./types";

export interface PreVendaApi {
  eu(): Promise<EuLead>;
  configuracao(): Promise<ConfiguracaoLead>;
  corretores(): Promise<Corretor[]>;
  lista(p: ParamsLista): Promise<ListaLeads>;
  numeros(): Promise<NumerosLead>;
  caso(id: string): Promise<CasoLead>;
  comando(id: string, comando: string, body: Record<string, unknown>, key: string): Promise<CasoLead>;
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
}

let current: PreVendaApi | null = null;
export const getPreVendaApi = (): PreVendaApi => (current ??= new HttpPreVendaApi());
/** Test seam: swap the adapter (a golden-backed one); `null` restores the real one. */
export const setPreVendaApi = (next: PreVendaApi | null): void => { current = next; };
