/**
 * Pure pt-BR labels + formatters for the "Semana por imóvel" tab. A missing
 * value is "—", never 0 (KB § PATTERNS/frontend/frontend-craft-canon.md §8).
 */
import { formatCents } from "@/lib/formatCurrency";
import type { AlertSeverity, BriefAlert, BriefProperty, DecisionGrade, DecisionStatus, Party, Quality } from "@/hooks/useMetaMeeting";

export const brl = (cents: number | null | undefined) => formatCents(cents);

export function fmtPct(v: number | null | undefined, digits = 1): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${v.toLocaleString("pt-BR", { minimumFractionDigits: digits, maximumFractionDigits: digits })}%`;
}

export function fmtNum(v: number | null | undefined, digits = 0): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return v.toLocaleString("pt-BR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** `2026-11-27` -> `27/11`. */
export function fmtDay(iso: string | null | undefined): string {
  return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}` : "—";
}

/** `2026-11-27` -> `27/11/2026`. */
export function fmtDayYear(iso: string | null | undefined): string {
  return iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : "—";
}

export const KIND_LABEL: Record<string, string> = {
  manter: "Manter como está",
  trocar_imovel: "Trocar o imóvel",
  trocar_criativo: "Trocar o criativo",
  mover_grupo: "Mover de grupo",
  pausar: "Pausar",
  mudar_verba: "Mudar a verba",
  novo_grupo: "Criar grupo novo",
  testar_formato: "Testar outro formato",
  pedir_material: "Pedir material",
  pedir_acesso: "Pedir acesso",
  corrigir_cadastro: "Corrigir cadastro",
  acao_comercial: "Ação comercial",
};

export const REASON_LABEL: Record<string, string> = {
  frequencia: "Frequência alta",
  custo: "Custo por lead",
  volume_corretor: "Volume para o corretor",
  concentracao_verba: "Verba concentrada",
  vendido: "Imóvel vendido",
  proposta: "Proposta em andamento",
  sem_material: "Sem material",
  rodizio: "Rodízio de criativo",
  promocao: "Promoção",
  teste: "Teste",
  sem_chance_ainda: "Sem chance ainda",
  qualidade_leads: "Qualidade dos leads",
  outro: "Outro",
};

export const PARTY_LABEL: Record<Party, string> = { senseys: "Senseys", one: "One", ambos: "Ambos" };

export const STATUS_LABEL: Record<DecisionStatus, string> = {
  open: "Aberta",
  done: "Feita",
  not_done: "Não feita",
  cancelled: "Cancelada",
  graded: "Avaliada",
};

export const QUALITY_LABEL: Record<Quality, string> = { bom: "Bom", misto: "Misto", ruim: "Ruim" };

export const QUALITY_REASON_LABEL: Record<string, string> = {
  perfil_errado: "Perfil errado",
  mcmv_faixa: "Faixa do MCMV",
  nao_responde: "Não responde",
  agendou_visita: "Agendou visita",
  so_pesquisando: "Só pesquisando",
  sem_retorno: "Sem retorno",
  outro: "Outro",
};

export const GRADE_LABEL: Record<DecisionGrade["grade"], string> = {
  improved: "Melhorou",
  worsened: "Piorou",
  unchanged: "Sem mudança",
  insufficient_data: "Dados insuficientes",
};

export const METRIC_LABEL: Record<string, string> = {
  cpl_cents: "CPL",
  leads: "Leads",
  frequency_period: "Frequência do período",
  link_ctr_pct: "CTR do link",
  hook_rate_pct: "Gancho 3 s",
  group_spend_share_pct: "Parcela da verba do grupo",
};

export const FREQUENCY_REASON: Record<string, string> = {
  period_reach_not_loaded: "alcance do período ainda não carregado",
  no_delivery: "sem veiculação na semana",
};

export const KEY_FLAG_LABEL: Record<string, string> = {
  key_from_ad_name: "código lido do nome do anúncio",
  roster_ambiguous: "código ambíguo no cadastro",
};

/** A metric value in the unit it was captured in (cents -> R$, pct -> %, frequency -> 2 decimals). */
export function fmtMetric(metric: string, value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  if (metric === "cpl_cents") return brl(value);
  if (metric.endsWith("_pct")) return fmtPct(value);
  if (metric === "frequency_period") return fmtNum(value, 2);
  return fmtNum(value);
}

export const SEVERITY_LABEL: Record<AlertSeverity, string> = { red: "Crítico", warn: "Atenção", info: "Informativo" };
export const SEVERITY_ORDER: Record<AlertSeverity, number> = { red: 0, warn: 1, info: 2 };

const n = (v: unknown): number | null => (typeof v === "number" ? v : null);

/** Alert title + the numbers that fired it, in plain pt-BR. Unknown code -> the server's own message. */
export function describeAlert(a: BriefAlert): { title: string; numbers: string } {
  const x = a.numbers;
  switch (a.code) {
    case "rotation_frequency":
      return {
        title: "Frequência alta: hora de rodar o criativo",
        numbers: `Frequência do período ${fmtNum(n(x.frequency_period), 2)} (atenção a partir de ${fmtNum(n(x.warn), 1)}, crítico a partir de ${fmtNum(n(x.red), 1)})`,
      };
    case "cpl_above_band":
      return {
        title: "CPL acima da meta do imóvel",
        numbers: `CPL ${brl(n(x.cpl_cents))} contra meta de ${brl(n(x.target_cents))} · ${fmtNum(n(x.leads))} leads`,
      };
    case "days_in_group":
      return {
        title: "Muito tempo no mesmo grupo",
        numbers: `${fmtNum(n(x.days_in_group))} dias no grupo (alerta a partir de ${fmtNum(n(x.warn_days))})`,
      };
    case "spend_concentration":
      return {
        title: "Imóvel concentra a verba do grupo",
        numbers: `${fmtPct(n(x.group_spend_share_pct))} da verba do grupo (limite ${fmtPct(n(x.limit_pct), 0)}) · ${fmtNum(n(x.properties_in_group))} imóveis no grupo`,
      };
    case "hook_low":
      return {
        title: "Vídeo não prende nos 3 primeiros segundos",
        numbers: `Gancho 3 s em ${fmtPct(n(x.hook_rate_pct))} (mínimo ${fmtPct(n(x.min_pct), 0)})`,
      };
    case "no_chance_yet":
      return {
        title: "Ainda sem chance de julgar",
        numbers: `Gasto ${brl(n(x.spend_cents))} (mínimo ${brl(n(x.min_spend_cents))}) · ${fmtNum(n(x.days_in_group))} dias no grupo (mínimo ${fmtNum(n(x.min_days_in_group))})`,
      };
    default:
      return {
        title: a.message ?? a.code,
        numbers: Object.entries(x)
          .map(([k, v]) => `${k}: ${v ?? "—"}`)
          .join(" · "),
      };
  }
}

/** The question an alert puts on the agenda. */
export function alertQuestion(code: string, a: BriefAlert): string {
  const x = a.numbers;
  switch (a.code) {
    case "rotation_frequency":
      return `Qual criativo novo entra no lugar do atual em ${code}?`;
    case "cpl_above_band":
      return `${code} está com CPL acima da meta: manter, trocar de imóvel ou ajustar a verba?`;
    case "days_in_group":
      return `${code} está há ${fmtNum(n(x.days_in_group))} dias no mesmo grupo: vale mover?`;
    case "spend_concentration":
      return `${code} concentra ${fmtPct(n(x.group_spend_share_pct), 0)} da verba do grupo: separar em conjunto próprio?`;
    case "hook_low":
      return `O gancho do vídeo de ${code} está fraco: há criativo novo?`;
    case "no_chance_yet":
      return `${code} ainda não teve chance de ser julgado: esperar ou reforçar a verba?`;
    default:
      return `${code}: ${a.message ?? a.code}`;
  }
}

export interface FlatAlert {
  /** Stable across renders: `<code>|<imóvel>|<grupo>`. */
  key: string;
  propertyCode: string;
  alert: BriefAlert;
}

export function flattenAlerts(properties: BriefProperty[]): FlatAlert[] {
  const out: FlatAlert[] = [];
  for (const p of properties) {
    for (const alert of p.alerts) {
      out.push({ key: `${alert.code}|${p.property_code}|${p.group.adset_id ?? "-"}`, propertyCode: p.property_code, alert });
    }
  }
  return out.sort(
    (a, b) =>
      SEVERITY_ORDER[a.alert.severity] - SEVERITY_ORDER[b.alert.severity] || a.propertyCode.localeCompare(b.propertyCode),
  );
}

/** Row identity: a property can sit in several groups. */
export const rowKey = (p: BriefProperty) => `${p.property_code}|${p.group.adset_id ?? "-"}`;
