/**
 * The Assistant's value metric: GET /api/assistant/valor/resumo?desde&ate -> {data} (migration 420; tier org, org admin only).
 * Loading = two signals off `data` (never `isLoading`); a period change keeps the previous numbers on screen with a refreshing marker.
 */
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

export const MOTIVOS_NAO_REALIZADA = ["cliente_nao_compareceu", "cliente_desistiu", "imovel_indisponivel", "outro"] as const;
export type MotivoNaoRealizada = (typeof MOTIVOS_NAO_REALIZADA)[number];

export interface NaoRealizadas { total: number; por_motivo: Record<MotivoNaoRealizada, number> }
export interface AssistantValor {
  desde: string;
  ate: string;
  leads_qualificados: { total: number; estagio_minimo: number; lead_pronto: number };
  visitas_confirmadas: { total: number };
  /** The cohort: visits CONFIRMED in the period and what became of them. `taxa_comparecimento` = realizadas / confirmadas (null with none). */
  visitas_resultado: { confirmadas: number; realizadas: number; nao_realizadas: NaoRealizadas; pendentes: number; taxa_comparecimento: number | null };
  tempo_primeira_resposta: {
    n: number; mediana_corrido_s: number | null; mediana_util_s: number | null; n_sem_util: number; por_agente: number; por_humano: number;
  };
}

export const PERIODOS = [
  { dias: 7, rotulo: "Últimos 7 dias" },
  { dias: 30, rotulo: "Últimos 30 dias" },
  { dias: 90, rotulo: "Últimos 90 dias" },
] as const;

function dia(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** `[desde, ate]` for "the last N days up to today" (both inclusive, local calendar days). */
export function periodo(dias: number, hoje = new Date()): { desde: string; ate: string } {
  const ini = new Date(hoje);
  ini.setDate(ini.getDate() - (dias - 1));
  return { desde: dia(ini), ate: dia(hoje) };
}

export const DIMENSOES_FUNIL = [
  { chave: "origem", rotulo: "Portal / origem" },
  { chave: "categoria_origem", rotulo: "Tipo de origem" },
  { chave: "corretor", rotulo: "Corretor" },
  { chave: "responsavel", rotulo: "Responsável pela visita" },
  { chave: "imovel", rotulo: "Imóvel" },
  { chave: "nenhuma", rotulo: "Somente o total" },
] as const;
export type DimensaoFunil = (typeof DIMENSOES_FUNIL)[number]["chave"];

export const ETAPAS_FUNIL = [
  { chave: "leads", rotulo: "Leads" },
  { chave: "qualificados", rotulo: "Qualificados" },
  { chave: "visitas_confirmadas", rotulo: "Visitas confirmadas" },
  { chave: "visitas_realizadas", rotulo: "Visitas realizadas" },
  { chave: "propostas", rotulo: "Propostas" },
  { chave: "propostas_aceitas", rotulo: "Propostas aceitas" },
  { chave: "fechamentos", rotulo: "Fechamentos" },
] as const;
export type EtapaFunil = (typeof ETAPAS_FUNIL)[number]["chave"];

export const TAXAS_FUNIL = [
  { chave: "qualificacao", rotulo: "Lead → qualificado" },
  { chave: "confirmacao", rotulo: "Qualificado → visita" },
  { chave: "comparecimento", rotulo: "Visita → realizada" },
  { chave: "proposta", rotulo: "Realizada → proposta" },
  { chave: "aceite", rotulo: "Proposta → aceita" },
  { chave: "fechamento", rotulo: "Aceita → fechamento" },
  { chave: "lead_fechamento", rotulo: "Lead → fechamento" },
] as const;
export type TaxaFunil = (typeof TAXAS_FUNIL)[number]["chave"];

export type LinhaFunil = {
  chave: string | null;
  rotulo: string;
  propostas_recusadas: number;
  propostas_total: number;
  taxas: Record<TaxaFunil, number | null>;
} & Record<EtapaFunil, number>;
export interface FunilConversao { desde: string; ate: string; dimensao: DimensaoFunil; total: LinhaFunil; linhas: LinhaFunil[] }

/** `GET /api/assistant/valor/funil`: the conversion funnel of the leads that entered in the period, cut by `dimensao`. */
export function useAssistantFunil(dias: number, dimensao: DimensaoFunil) {
  const { desde, ate } = periodo(dias);
  const q = useQuery({
    queryKey: ["assistant", "funil", desde, ate, dimensao],
    queryFn: async () =>
      (await api.get<{ data: FunilConversao }>(`/api/assistant/valor/funil?desde=${desde}&ate=${ate}&dimensao=${dimensao}`)).data,
    placeholderData: keepPreviousData,
    retry: false,
  });
  return { ...q, showSkeleton: q.isPending && !q.data, isRefreshing: q.isFetching && !!q.data };
}

export function useAssistantValor(dias: number) {
  const { desde, ate } = periodo(dias);
  const q = useQuery({
    queryKey: ["assistant", "valor", desde, ate],
    queryFn: async () => (await api.get<{ data: AssistantValor }>(`/api/assistant/valor/resumo?desde=${desde}&ate=${ate}`)).data,
    placeholderData: keepPreviousData,
    retry: false,
  });
  return { ...q, showSkeleton: q.isPending && !q.data, isRefreshing: q.isFetching && !!q.data };
}

/** "45 s" / "12 min" / "3 h 20 min" / "2 d 4 h"; null = the number does not exist (shown as a dash, never as zero). */
export function duracao(s: number | null): string {
  if (s === null) return "—";
  if (s < 60) return `${s} s`;
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h} h${m % 60 ? ` ${m % 60} min` : ""}`;
  return `${Math.floor(h / 24)} d${h % 24 ? ` ${h % 24} h` : ""}`;
}

export function porcento(taxa: number | null): string {
  return taxa === null ? "—" : new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 }).format(taxa);
}
