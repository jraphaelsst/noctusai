/**
 * Julia v3 (CONTRACT §12.5/§12.7) — report destination, catalog source, and the per-lead reports.
 *
 *   GET|PUT /api/julia/relatorio-destino    org admin write: PUT {modo: usuario|responsavel, usuario_id}
 *   GET|PUT /api/julia/catalogo-fonte       org admin write: {fonte: vista|espelho}
 *   GET     /api/julia/contatos/{id}/relatorios   newest first
 *
 * Envelope `{data: …}`. The offered-properties field access lives in ONE adapter (`imoveisOferecidos`) so a backend
 * rename is a one-line change.
 */
import { useQuery } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { api } from "@/lib/api";

export type ModoRelatorioDestino = "usuario" | "responsavel";
export interface RelatorioDestino {
  modo: ModoRelatorioDestino;
  usuario_id: string | null;
  usuario_nome: string | null;
  /** The chosen user's WhatsApp, read from noc (core). Null = the user has none registered. */
  telefone_resolvido: string | null;
  /** Owner/admin people with their noc WhatsApp (admin-only endpoint). */
  candidatos?: { id: string; nome: string | null; telefone: string | null; org_role?: string }[];
}
export interface RelatorioDestinoUpdate {
  modo: ModoRelatorioDestino;
  usuario_id: string | null;
}
export type FonteCatalogo = "vista" | "espelho";
export interface CatalogoFonte {
  fonte: FonteCatalogo;
}
export type TipoRelatorio = "handoff" | "conclusao" | "alerta";
export type EnvioStatus = "pendente" | "enviado" | "falhou" | "sem_destino";
export interface RelatorioJulia {
  id: string;
  tipo: TipoRelatorio;
  texto: string;
  dados: Record<string, unknown> | null;
  destino_e164: string | null;
  envio_status: EnvioStatus;
  envio_erro: string | null;
  created_at: string;
}
export interface ImovelOferecido {
  codigo: string;
  link: string | null;
}

export const RELATORIO_DESTINO_KEY = ["sw", "julia", "relatorio-destino"] as const;
export const CATALOGO_FONTE_KEY = ["sw", "julia", "catalogo-fonte"] as const;
export const juliaRelatoriosKey = (contatoId: string | null) => ["sw", "julia", "relatorios-lead", contatoId] as const;

/** The ONLY place that knows how offered properties arrive on a lead/contato payload. */
export function imoveisOferecidos(payload: unknown): ImovelOferecido[] {
  const p = (payload ?? {}) as {
    imoveis_oferecidos?: unknown;
    imoveis_oferecidos_links?: unknown;
  };
  const links = new Map<string, string | null>();
  if (Array.isArray(p.imoveis_oferecidos_links)) {
    for (const it of p.imoveis_oferecidos_links as { codigo?: unknown; link?: unknown }[]) {
      if (it && typeof it.codigo === "string") links.set(it.codigo, typeof it.link === "string" ? it.link : null);
    }
  }
  const codigos = Array.isArray(p.imoveis_oferecidos)
    ? (p.imoveis_oferecidos as unknown[]).filter((c): c is string => typeof c === "string")
    : [...links.keys()];
  return codigos.map((codigo) => ({ codigo, link: links.get(codigo) ?? null }));
}

export function useRelatorioDestino() {
  return useQuery({
    queryKey: RELATORIO_DESTINO_KEY,
    queryFn: async () => (await api.get<{ data: RelatorioDestino }>("/api/julia/relatorio-destino")).data,
  });
}

export interface RelatoriosSemDestino {
  total: number;
  ultimo_em: string | null;
  destino_com_whatsapp: boolean;
  mostrar: boolean;
}

/** Reports stored `sem_destino` (last 30 days): nobody with a WhatsApp received them. Org admins only. */
export function useRelatoriosSemDestino(enabled = true) {
  return useQuery({
    queryKey: ["julia", "relatorios-sem-destino"],
    enabled,
    queryFn: async () => (await api.get<{ data: RelatoriosSemDestino }>("/api/julia/relatorios-sem-destino")).data,
  });
}

export function useSalvarRelatorioDestino() {
  return useCacheWriteMutation<{ data: RelatorioDestino }, RelatorioDestinoUpdate & { usuario_nome?: string | null }>({
    mutationFn: ({ modo, usuario_id }) => api.put<{ data: RelatorioDestino }>("/api/julia/relatorio-destino", { modo, usuario_id }),
    // Draw the choice at once; the resolved WhatsApp is noc's answer (commit/settle), never guessed here.
    targets: (v) => [
      {
        queryKey: RELATORIO_DESTINO_KEY,
        optimistic: (old: RelatorioDestino | undefined) =>
          old ? { ...old, modo: v.modo, usuario_id: v.usuario_id, usuario_nome: v.usuario_nome ?? old.usuario_nome } : old,
        commit: (_old: RelatorioDestino | undefined, res: { data: RelatorioDestino }) => res.data,
      },
    ],
  });
}

export function useCatalogoFonte() {
  return useQuery({
    queryKey: CATALOGO_FONTE_KEY,
    queryFn: async () => (await api.get<{ data: CatalogoFonte }>("/api/julia/catalogo-fonte")).data,
  });
}

export function useSalvarCatalogoFonte() {
  return useCacheWriteMutation<{ data: CatalogoFonte }, CatalogoFonte>({
    mutationFn: (body) => api.put<{ data: CatalogoFonte }>("/api/julia/catalogo-fonte", body),
    targets: (body) => [{ queryKey: CATALOGO_FONTE_KEY, optimistic: () => body, commit: (_old: CatalogoFonte | undefined, res: { data: CatalogoFonte }) => res.data }],
  });
}

export function useJuliaRelatorios(contatoId: string | null) {
  return useQuery({
    queryKey: juliaRelatoriosKey(contatoId),
    enabled: !!contatoId,
    retry: false,
    queryFn: async () =>
      (await api.get<{ data: RelatorioJulia[] }>(`/api/julia/contatos/${encodeURIComponent(contatoId as string)}/relatorios`)).data,
    placeholderData: (prev) => prev,
  });
}
