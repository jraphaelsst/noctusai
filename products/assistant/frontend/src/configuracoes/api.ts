/**
 * The data seam of the owner's "Configurações" tabs (Leads + Processos): ONE interface (`ConfiguracoesApi`) and its adapter over the
 * assistant BFF. Only the calls the rest of the product does not already make live here (the reads of `/eu`, the Leads configuration, the
 * broker roster and the Processos team reuse their modules' seams). Tests swap it with `setConfiguracoesApi`. Every write is owner only
 * on the server (403 for anyone else) and carries an `Idempotency-Key`; the two configurations also carry the version the screen READ
 * (`versao_base`), so a save over somebody else's newer one is a 409, never a silent overwrite.
 */
import { api } from "@/lib/api";
import type { ConfiguracaoLead } from "@/leads/types";

export type PapelLead = "coordenacao" | "gerencia";
/** A member of the org as the Leads module sees it (`GET /api/pre-venda/equipe`): `papeis` also carries `dono` / `admin` (from the org). */
export interface MembroLead { user_id: string; nome: string | null; papeis: string[] }
export interface MotivoLead { chave: string; rotulo: string }
/** The whole stored Leads configuration (`ConfigConteudo`): what PUT /configuracao replaces. */
export interface ConteudoLeads {
  ativo: boolean;
  entrada: Record<string, unknown>;
  motivos: MotivoLead[];
  rotulos: Record<string, unknown>;
}

export interface Titular { user_id: string | null; capacidade: string; problema: string | null }
/** `GET /api/processos/configuracao`: the two required responsibles, who approves the contract, and the version of the whole set. */
export interface ConfiguracaoProcessos {
  responsavel_padrao: Titular;
  responsavel_pos_venda: Titular;
  aprovadores: string[];
  /** "Modo implantação": who receives EVERY processos notice instead of the intended person (empty = off). */
  avisos_implantacao: string[];
  validos: boolean;
  versao: string;
}
export interface ConfiguracaoProcessosIn {
  versao_base: string;
  responsavel_padrao?: string;
  responsavel_pos_venda?: string;
  aprovadores?: string[];
  avisos_implantacao?: string[];
}

export interface ConfiguracoesApi {
  equipeLeads(): Promise<MembroLead[]>;
  definirPapeis(userId: string, papeis: PapelLead[], key: string): Promise<MembroLead>;
  salvarConfiguracaoLeads(body: { versao_base: number; conteudo: ConteudoLeads }, key: string): Promise<ConfiguracaoLead>;
  configuracaoProcessos(): Promise<ConfiguracaoProcessos>;
  salvarConfiguracaoProcessos(body: ConfiguracaoProcessosIn, key: string): Promise<ConfiguracaoProcessos>;
}

const idem = (key: string) => ({ headers: { "Idempotency-Key": key } });

export class HttpConfiguracoesApi implements ConfiguracoesApi {
  equipeLeads = async () => (await api.get<{ data: MembroLead[] }>("/api/pre-venda/equipe")).data;
  definirPapeis = async (userId: string, papeis: PapelLead[], key: string) =>
    (await api.put<{ data: MembroLead }>(`/api/pre-venda/equipe/${userId}`, { papeis }, idem(key))).data;
  salvarConfiguracaoLeads = async (body: { versao_base: number; conteudo: ConteudoLeads }, key: string) =>
    (await api.put<{ data: ConfiguracaoLead }>("/api/pre-venda/configuracao", body, idem(key))).data;
  configuracaoProcessos = async () => (await api.get<{ data: ConfiguracaoProcessos }>("/api/processos/configuracao")).data;
  salvarConfiguracaoProcessos = async (body: ConfiguracaoProcessosIn, key: string) =>
    (await api.put<{ data: ConfiguracaoProcessos }>("/api/processos/configuracao", body, idem(key))).data;
}

let current: ConfiguracoesApi | null = null;
export const getConfiguracoesApi = (): ConfiguracoesApi => (current ??= new HttpConfiguracoesApi());
/** Test seam: swap the adapter; `null` restores the real one. */
export const setConfiguracoesApi = (next: ConfiguracoesApi | null): void => { current = next; };

/**
 * The machine key of a new closing reason, made from its label once (`^[a-z][a-z0-9_.-]{0,59}$`, the server's pattern) and never changed
 * afterwards: closed leads keep pointing at it when the label is renamed. Accents are dropped, anything else becomes `_`; a key already in
 * the list gets `_2`, `_3`...
 */
export function chaveDoRotulo(rotulo: string, usadas: ReadonlySet<string>): string {
  let base = rotulo.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
  if (!/^[a-z]/.test(base)) base = base ? `motivo_${base}` : "motivo";
  base = base.slice(0, 50).replace(/_+$/, "");
  let chave = base;
  for (let n = 2; usadas.has(chave); n++) chave = `${base}_${n}`;
  return chave;
}

/**
 * The stored Leads configuration rebuilt from what GET answered, with ONLY the reasons and the default responsible replaced: every other
 * field goes back exactly as it came. `null` when the read lacks a stored part (never guess it: saving would reset it).
 */
export function conteudoLeads(cfg: ConfiguracaoLead, motivos: MotivoLead[], responsavelId: string | null): ConteudoLeads | null {
  if (!cfg.entrada || !cfg.rotulos) return null;
  return { ativo: cfg.ativo, entrada: { ...cfg.entrada, responsavel_id: responsavelId }, motivos, rotulos: cfg.rotulos };
}
