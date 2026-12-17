/**
 * useLeadFunil — the lead's person, intention and stage (`/api/leads/{id}/funil`, migration 433).
 *
 * The two writes are compare-and-set: they send the funil the screen SAW (`de`), and the server answers
 * 409 `estagio_mudou` when someone moved the lead meanwhile. The server's answer is the whole view
 * (stage + dated history), so it is written straight into the cache (`useCacheWriteMutation` commit) —
 * no refetch needed for the screen to be right. No `placeholderData`: the key is one lead, and showing
 * another lead's stage while this one loads would be a lie.
 */
import { useQuery } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";
import { api } from "@/lib/api";

export type LeadIntencao = "comprar" | "vender";

export interface LeadFunilEvento {
  em: string;
  evento: string;
  intencao: LeadIntencao | null;
  estagio: string | null;
  de_intencao: LeadIntencao | null;
  de_estagio: string | null;
  ator_kind: string | null;
}

export interface LeadFunil {
  lead_id: string;
  funil: string;
  intencao: LeadIntencao;
  estagio: string;
  terminal: boolean;
  intencoes: { valor: LeadIntencao; rotulo: string }[];
  estagios: { valor: string; rotulo: string }[];
  pessoa: { id: string; nome: string | null } | null;
  historico: LeadFunilEvento[];
}

interface Envelope<T> {
  data: T;
}

export const leadFunilKey = (leadId: string) => ["sw", "lead-funil", leadId] as const;

const base = (leadId: string) => `/api/leads/${encodeURIComponent(leadId)}/funil`;

export function useLeadFunil(leadId: string | null | undefined) {
  return useQuery<LeadFunil>({
    queryKey: leadFunilKey(leadId ?? "__none__"),
    queryFn: async () => (await api.get<Envelope<LeadFunil>>(base(leadId as string))).data,
    enabled: !!leadId,
  });
}

export function useLeadFunilMutations(leadId: string) {
  const targets = [{ queryKey: leadFunilKey(leadId), commit: (_old: LeadFunil | undefined, novo: LeadFunil) => novo }];
  const mudarEstagio = useCacheWriteMutation<LeadFunil, { de: string; para: string }>({
    mutationFn: async (body) => (await api.post<Envelope<LeadFunil>>(`${base(leadId)}/estagio`, body)).data,
    targets,
  });
  const mudarIntencao = useCacheWriteMutation<LeadFunil, { de: string; para: LeadIntencao }>({
    mutationFn: async (body) => (await api.post<Envelope<LeadFunil>>(`${base(leadId)}/intencao`, body)).data,
    targets,
  });
  return { mudarEstagio, mudarIntencao };
}
