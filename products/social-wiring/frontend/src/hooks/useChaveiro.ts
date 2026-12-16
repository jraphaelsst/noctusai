/**
 * Chaveiro — custody of the keys owners leave with the office (backend `app/modules/chaveiro`, migration 432).
 *
 *   GET   /api/chaveiro?status&codigo_imovel&q&portador        → {chaves, total, por_status}
 *   POST  /api/chaveiro {codigo_imovel, tipo, descricao, quantidade} → {chaves}
 *   GET   /api/chaveiro/buscar?q=                              → {tipo: chave|imovel|nada, referencia?, codigo_imovel?, chaves}
 *   GET   /api/chaveiro/parceiros                              → {parceiros}  (partner corretores, CPF masked)
 *   GET   /api/chaveiro/{ref}                                  → ChaveDetalhe {chave, historico, acoes}
 *   PATCH /api/chaveiro/{ref} {tipo?, descricao?}              → ChaveDetalhe
 *   POST  /api/chaveiro/{ref}/termo/previa {acao, portador, finalidade} → {titulo, paragrafos}
 *   POST  /api/chaveiro/{ref}/retirar | /entregar-proprietario {…, assinatura_png} → ChaveDetalhe
 *   POST  /api/chaveiro/{ref}/devolver | receber | perder | encontrar | baixar {observacao?} → ChaveDetalhe
 *   GET   /api/chaveiro/etiquetas.pdf?ids|codigo_imovel&formato · /api/chaveiro/{ref}/termos/{event_id}.pdf
 *
 * Owners / new owners are SW clientes (picked from `GET /api/imoveis/{codigo}/proprietarios` or the clientes search,
 * or created by the move); a typed CPF that is already someone's answers 409 `PESSOA_JA_CADASTRADA` with that person
 * (`pessoaJaCadastrada`) so the user confirms who it is.
 *
 * Every movement answers the key's full detail, so a write puts that answer into the detail cache and patches the
 * key in every cached list (one round trip); counts converge in the background. Loading = two signals off `data`
 * (never `isLoading`).
 */
import { useQuery } from "@tanstack/react-query";

import { listOps, useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { api } from "@/lib/api";
import { apiUrl } from "@/lib/apiBase";
import { authenticatedFetch } from "@/lib/file-download";

export type StatusChave = "no_escritorio" | "retirada" | "com_proprietario" | "perdida" | "baixada";
export type TipoChave = "porta" | "portao" | "apartamento" | "controle_remoto" | "cadeado" | "tag" | "outra";
export type TipoPortador = "corretor" | "corretor_parceiro" | "proprietario" | "novo_proprietario";
export type TipoEvento =
  | "created" | "imported_initial_state" | "chave_retirada" | "chave_devolvida" | "chave_entregue_ao_proprietario"
  | "chave_recebida_do_proprietario" | "chave_perdida" | "chave_encontrada" | "chave_baixada";

export const STATUS_ROTULO: Record<StatusChave, string> = {
  no_escritorio: "No escritório", retirada: "Retirada", com_proprietario: "Com o proprietário", perdida: "Perdida",
  baixada: "Baixada",
};
export const STATUS_COR: Record<StatusChave, string> = {
  no_escritorio: "#16a34a", retirada: "#d97706", com_proprietario: "#2563eb", perdida: "#dc2626", baixada: "#6b7280",
};
export const TIPO_ROTULO: Record<TipoChave, string> = {
  porta: "Porta", portao: "Portão", apartamento: "Apartamento", controle_remoto: "Controle remoto", cadeado: "Cadeado",
  tag: "Tag / cartão", outra: "Outra",
};
export const PORTADOR_ROTULO: Record<TipoPortador, string> = {
  corretor: "Corretor da casa", corretor_parceiro: "Corretor parceiro", proprietario: "Proprietário",
  novo_proprietario: "Novo proprietário",
};

export interface PortadorAtual {
  tipo: TipoPortador;
  nome: string;
  corretor_id?: string;
  parceiro_id?: string;
  cliente_id?: string;
  desde: string | null;
  prazo_devolucao: string | null;
}

export interface Chave {
  id: string;
  referencia: string;
  numero: number;
  codigo_imovel: string;
  tipo: TipoChave;
  tipo_rotulo: string;
  descricao: string | null;
  status: StatusChave;
  status_rotulo: string;
  portador_atual: PortadorAtual | null;
  created_at: string;
  updated_at: string;
}

export interface EventoChave {
  id: string;
  seq: number;
  tipo: TipoEvento;
  rotulo: string;
  de: StatusChave | null;
  para: StatusChave | null;
  quando: string;
  ator_id: string | null;
  portador: { tipo: TipoPortador; nome: string } | null;
  observacao: string | null;
  finalidade: string | null;
  prazo_devolucao: string | null;
  termo: { assinado_em: string; assinante: string } | null;
}

export interface ChaveDetalhe {
  chave: Chave;
  historico: EventoChave[];
  acoes: TipoEvento[];
}

export interface ListaChaves {
  chaves: Chave[];
  total: number;
  por_status: Record<StatusChave, number>;
}

export interface FiltrosChaves {
  status?: StatusChave;
  codigo_imovel?: string;
  q?: string;
  portador?: string;
}

export interface CorretorParceiro {
  id: string;
  nome: string;
  creci: string | null;
  telefone: string | null;
  cpf_mascarado: string | null;
}

export interface ParceiroNovo {
  nome: string;
  creci?: string;
  telefone?: string;
  cpf?: string;
}

export interface ClienteNovo {
  nome: string;
  celular?: string;
  cpf?: string;
}

/** Always a REFERENCE to where the person lives (exactly one of the fields of its kind). */
export interface PortadorRef {
  tipo: TipoPortador;
  corretor_id?: string;
  parceiro_id?: string;
  cliente_id?: string;
  novo_parceiro?: ParceiroNovo;
  novo_cliente?: ClienteNovo;
}

/** The person a typed CPF already belongs to (409 `PESSOA_JA_CADASTRADA`). */
export interface PessoaExistente {
  tipo: "corretor_parceiro" | "cliente";
  id: string;
  nome: string;
  cpf_mascarado: string | null;
}

/** The existing person of a `PESSOA_JA_CADASTRADA` refusal, or null for any other error. */
export function pessoaJaCadastrada(err: unknown): PessoaExistente | null {
  const erro = (err as { body?: { error?: { code?: unknown; details?: { pessoa?: unknown } } } } | null)?.body?.error;
  if (erro?.code !== "PESSOA_JA_CADASTRADA") return null;
  const p = erro.details?.pessoa as PessoaExistente | undefined;
  return p && typeof p.id === "string" ? p : null;
}

export type AcaoAssinada = "retirar" | "entregar_proprietario";
export type VerboSimples = "devolver" | "receber" | "perder" | "encontrar" | "baixar";

export const CHAVEIRO_KEY = ["sw", "chaveiro"] as const;
const BASE = "/api/chaveiro";
const listaKey = (f: FiltrosChaves) => [...CHAVEIRO_KEY, "lista", f] as const;
const detalheKey = (ref: string) => [...CHAVEIRO_KEY, "chave", ref] as const;

function qs(f: FiltrosChaves): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) if (v) p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
}

const sinais = <T,>(q: { isPending: boolean; isFetching: boolean; data: T | undefined }) => ({
  showSkeleton: q.isPending && !q.data,
  isRefreshing: q.isFetching && !!q.data,
});

export function useChaves(filtros: FiltrosChaves, enabled = true) {
  const q = useQuery({
    enabled,
    queryKey: listaKey(filtros),
    queryFn: () => api.get<ListaChaves>(`${BASE}${qs(filtros)}`),
  });
  return { ...q, ...sinais(q) };
}

export function useChave(ref: string | undefined) {
  const q = useQuery({
    enabled: !!ref,
    queryKey: detalheKey(ref ?? ""),
    queryFn: () => api.get<ChaveDetalhe>(`${BASE}/${encodeURIComponent(ref ?? "")}`),
  });
  return { ...q, ...sinais(q) };
}

export function useParceiros(enabled = true) {
  const q = useQuery({
    enabled,
    queryKey: [...CHAVEIRO_KEY, "parceiros"],
    queryFn: async () => (await api.get<{ parceiros: CorretorParceiro[] }>(`${BASE}/parceiros`)).parceiros,
  });
  return { ...q, ...sinais(q) };
}

/** The exact words the person signs. A POST that writes nothing: read as a query keyed by what is being signed. */
export function useTermoPrevia(ref: string, acao: AcaoAssinada, portador: PortadorRef | null, finalidade: string) {
  const q = useQuery({
    enabled: !!portador,
    queryKey: [...CHAVEIRO_KEY, "termo-previa", ref, acao, portador, finalidade],
    queryFn: () => api.post<{ titulo: string; paragrafos: string[] }>(
      `${BASE}/${encodeURIComponent(ref)}/termo/previa`, { acao, portador, finalidade: finalidade || null }),
    staleTime: 60_000,
  });
  return { ...q, ...sinais(q) };
}

/** Every key-changing write: the answer is the key's detail → the detail cache + the key in every cached list. */
function alvosDoDetalhe(ref: string) {
  return [
    { queryKey: detalheKey(ref), commit: (_old: ChaveDetalhe | undefined, r: ChaveDetalhe) => r },
    {
      queryKey: [...CHAVEIRO_KEY, "lista"],
      match: "prefix" as const,
      commit: (old: ListaChaves | undefined, r: ChaveDetalhe) =>
        old ? { ...old, chaves: listOps.update(old.chaves, r.chave.id, () => r.chave) ?? old.chaves } : old,
    },
  ];
}

export function useCriarChaves() {
  return useCacheWriteMutation<{ chaves: Chave[] }, { codigo_imovel: string; tipo: TipoChave; descricao?: string; quantidade: number }>({
    mutationFn: (body) => api.post<{ chaves: Chave[] }>(BASE, body),
    targets: (vars) => [{
      queryKey: [...CHAVEIRO_KEY, "lista"],
      match: "prefix",
      // only the lists that would show these keys: every key, or this imóvel's
      predicate: (key) => {
        const f = (key[3] ?? {}) as FiltrosChaves;
        return !f.status && !f.q && !f.portador && (!f.codigo_imovel || f.codigo_imovel.toUpperCase() === vars.codigo_imovel.toUpperCase());
      },
      commit: (old: ListaChaves | undefined, r) => old
        ? { ...old, chaves: [...old.chaves, ...r.chaves], total: old.total + r.chaves.length } : old,
    }],
    invalidate: [[...CHAVEIRO_KEY, "lista"]],
  });
}

export function useEditarChave(ref: string) {
  return useCacheWriteMutation<ChaveDetalhe, { tipo?: TipoChave; descricao?: string | null }>({
    mutationFn: (body) => api.patch<ChaveDetalhe>(`${BASE}/${encodeURIComponent(ref)}`, body),
    targets: alvosDoDetalhe(ref),
  });
}

export function useMovimentoSimples(ref: string) {
  return useCacheWriteMutation<ChaveDetalhe, { verbo: VerboSimples; observacao?: string }>({
    mutationFn: ({ verbo, observacao }) =>
      api.post<ChaveDetalhe>(`${BASE}/${encodeURIComponent(ref)}/${verbo}`, { observacao: observacao || null }),
    targets: alvosDoDetalhe(ref),
    invalidate: [[...CHAVEIRO_KEY, "lista"]],
  });
}

export function useMovimentoAssinado(ref: string) {
  return useCacheWriteMutation<ChaveDetalhe, {
    acao: AcaoAssinada; portador: PortadorRef; finalidade?: string; observacao?: string; assinatura_png: string;
  }>({
    mutationFn: ({ acao, ...body }) => api.post<ChaveDetalhe>(
      `${BASE}/${encodeURIComponent(ref)}/${acao === "retirar" ? "retirar" : "entregar-proprietario"}`,
      { ...body, acao, finalidade: body.finalidade || null, observacao: body.observacao || null }),
    targets: alvosDoDetalhe(ref),
    // a new partner corretor or a new cliente may have been registered by this move
    invalidate: [[...CHAVEIRO_KEY, "lista"], [...CHAVEIRO_KEY, "parceiros"], ["sw", "clientes"]],
  });
}

/** "16/12/2026, 14:05" (pt-BR, local time); "" for no date. */
export function desdeQuando(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

export function urlEtiquetas(opcoes: { ids?: string[]; codigo_imovel?: string; formato?: "a4" | "rolo" }): string {
  const p = new URLSearchParams();
  if (opcoes.ids?.length) p.set("ids", opcoes.ids.join(","));
  if (opcoes.codigo_imovel) p.set("codigo_imovel", opcoes.codigo_imovel);
  p.set("formato", opcoes.formato ?? "a4");
  return `${BASE}/etiquetas.pdf?${p.toString()}`;
}

export const urlTermo = (ref: string, eventId: string) =>
  `${BASE}/${encodeURIComponent(ref)}/termos/${encodeURIComponent(eventId)}.pdf`;

/**
 * Open an authenticated PDF (label sheet / signed termo) in a new tab, ready to print. The tab is opened
 * synchronously (inside the click) so no popup blocker eats it, then pointed at the fetched blob. A failure closes
 * the tab and throws -- the caller shows the message; never a silent no-op.
 */
export async function abrirPdf(path: string): Promise<void> {
  const aba = window.open("", "_blank");
  try {
    const resp = await authenticatedFetch(apiUrl(path));
    if (!resp.ok) {
      let msg = "Não foi possível abrir o PDF.";
      try {
        const corpo = await resp.json();
        msg = corpo?.error?.message ?? corpo?.detail ?? msg;
      } catch { /* not JSON: keep the generic sentence */ }
      throw new Error(msg);
    }
    const url = URL.createObjectURL(await resp.blob());
    if (aba) aba.location.href = url;
    else window.location.assign(url);
  } catch (e) {
    aba?.close();
    throw e;
  }
}
