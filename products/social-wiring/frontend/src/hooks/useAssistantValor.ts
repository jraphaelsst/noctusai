/**
 * The Assistant's value metric: GET /api/assistant/valor/resumo?desde&ate -> {data} (migration 423; tier org, org admin only).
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
  { chave: "corretor", rotulo: "Corretor da etapa" },
  { chave: "responsavel", rotulo: "Responsável da etapa" },
  { chave: "imovel", rotulo: "Imóvel da etapa" },
  { chave: "nenhuma", rotulo: "Somente o total" },
] as const;
export type DimensaoFunil = (typeof DIMENSOES_FUNIL)[number]["chave"];

/** Lead part of the funnel: the unit is the LEAD (furthest-stage rule: reaching a stage counts every earlier one). */
export const ETAPAS_LEAD = [
  { chave: "leads", rotulo: "Leads" },
  { chave: "qualificados", rotulo: "Qualificados" },
  { chave: "visita_marcada", rotulo: "Visita marcada" },
  { chave: "visita_realizada", rotulo: "Visita realizada" },
  { chave: "com_proposta", rotulo: "Com proposta" },
] as const;
/** Proposta part: the unit is the PROPOSTA (a lead can have several). */
export const ETAPAS_PROPOSTA = [
  { chave: "criadas", rotulo: "Propostas criadas" },
  { chave: "aceitas", rotulo: "Aceitas" },
  { chave: "fechadas", rotulo: "Negócio fechado" },
] as const;
export const DESFECHOS_PROPOSTA = [
  { chave: "aberta", rotulo: "Em aberto" },
  { chave: "recusada", rotulo: "Recusada" },
  { chave: "aceita", rotulo: "Aceita (sem fechamento)" },
  { chave: "fechada", rotulo: "Negócio fechado" },
  { chave: "distratada", rotulo: "Distratada" },
] as const;
export type DesfechoProposta = (typeof DESFECHOS_PROPOSTA)[number]["chave"];
/** The key the API uses for the "(sem informação)" row in the drill-down filter. */
export const SEM_INFORMACAO = "sem_informacao";

/** One stage of a row: `n` entities attributed to this row AT this stage; `taxa` = avancaram / n (<= 1). null = does not apply / unknown. */
export interface CelulaFunil { etapa: string; n: number | null; avancaram: number | null; taxa: number | null; implicitos?: number }
export interface LinhaFunil { chave: string | null; rotulo: string; categoria?: string | null; etapas: CelulaFunil[] }
export interface LinhaFunilLeads extends LinhaFunil { taxa_total?: number | null }
export interface LinhaFunilPropostas extends LinhaFunil { desfechos: Record<DesfechoProposta, number | null> }
export interface FunilConversao {
  desde: string;
  ate: string;
  dimensao: DimensaoFunil;
  leads: { unidade: "lead"; total: LinhaFunilLeads; linhas: LinhaFunilLeads[] };
  propostas: {
    unidade: "proposta";
    fechamento_fonte: "disponivel" | "indisponivel";
    leads_com_proposta: number;
    negocios_sem_proposta: number | null;
    total: LinhaFunilPropostas;
    linhas: LinhaFunilPropostas[];
  };
}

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

export interface PropostaItem {
  proposta_id: string;
  lead_id: string;
  atendimento_id: string | null;
  imovel_codigo: string | null;
  desfecho: DesfechoProposta;
  criada_em: string;
  aceita_em: string | null;
  recusada_em: string | null;
  fechado_em: string | null;
  distratado_em: string | null;
  corretores: { id: string; nome: string | null }[];
  responsavel: { id: string; nome: string | null } | null;
}
export interface FiltroPropostas { dimensao: DimensaoFunil; chave: string | null; desfecho: DesfechoProposta | null }

/** `GET /api/assistant/valor/propostas`: the cohort's propostas one by one with their outcome (the funnel's drill-down). */
export function useAssistantPropostas(dias: number, filtro: FiltroPropostas) {
  const { desde, ate } = periodo(dias);
  const params = new URLSearchParams({ desde, ate, dimensao: filtro.dimensao });
  if (filtro.chave !== null) params.set("chave", filtro.chave);
  if (filtro.desfecho !== null) params.set("desfecho", filtro.desfecho);
  const q = useQuery({
    queryKey: ["assistant", "propostas", desde, ate, filtro.dimensao, filtro.chave, filtro.desfecho],
    queryFn: async () =>
      (await api.get<{ data: { total: number; itens: PropostaItem[]; fechamento_fonte: string } }>(`/api/assistant/valor/propostas?${params}`)).data,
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
