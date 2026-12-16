/** The words of the leads table and its reports: every wire value has ONE plain pt-BR label here, and dates are moved here. */
import { fData, hojeIso } from "@/processos/format";
import type { EventoRelatorio, FiltrosRelatorio, ItemRelatorio, Opcoes, ParamsTabela, Plano, Temperatura, TipoLead, TipoRelatorio, Transacao, Visao } from "./types";

export const TEMPERATURAS: Record<Temperatura, { rotulo: string; cor: string }> = {
  quente: { rotulo: "Quente", cor: "#d64545" }, morno: { rotulo: "Morno", cor: "#e08a1e" }, frio: { rotulo: "Frio", cor: "#3f7fd1" },
};
export const TRANSACOES: Record<Transacao, string> = { venda: "Venda", locacao: "Locação" };
export const TIPOS: Record<TipoLead, string> = { novo: "Novo", retorno: "Retorno", desconhecido: "Não sei" };
export const PLANOS: Record<Plano, string> = { simples: "Simples", destaque: "Destaque", super_destaque: "Super destaque", triplo_destaque: "Triplo destaque" };
export const KINDS: Record<TipoRelatorio, { rotulo: string; cor: string }> = {
  semanal: { rotulo: "Semanal", cor: "#3f7fd1" }, mensal: { rotulo: "Mensal", cor: "#2f9e6e" }, personalizado: { rotulo: "Personalizado", cor: "#8a63d2" },
};
export const pares = <K extends string>(r: Record<K, string>): [K, string][] => Object.entries(r) as [K, string][];

const utc = (iso: string): Date => new Date(`${iso}T12:00:00Z`);
const isoDe = (d: Date): string => d.toISOString().slice(0, 10);
export const ehData = (v: string | null | undefined): v is string => !!v && /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(utc(v).getTime()) && isoDe(utc(v)) === v;

/** One month / week back or forward; a month step lands on its first day, so the 31st never skips a month. */
export function andar(visao: Visao, ref: string, passo: -1 | 1): string {
  const d = utc(ref);
  if (visao === "semana") d.setUTCDate(d.getUTCDate() + 7 * passo);
  else { d.setUTCDate(1); d.setUTCMonth(d.getUTCMonth() + passo); }
  return isoDe(d);
}
/** The first and last day of the month / week of `ref` (a week goes Monday to Sunday, as on the server). */
export function limites(visao: "mes" | "semana", ref: string): { de: string; ate: string } {
  const a = utc(ref);
  if (visao === "semana") a.setUTCDate(a.getUTCDate() - ((a.getUTCDay() + 6) % 7));
  else a.setUTCDate(1);
  const b = new Date(a);
  if (visao === "semana") b.setUTCDate(b.getUTCDate() + 6);
  else { b.setUTCMonth(b.getUTCMonth() + 1); b.setUTCDate(0); }
  return { de: isoDe(a), ate: isoDe(b) };
}
export const nomeDoMes = (iso: string): string => new Intl.DateTimeFormat("pt-BR", { timeZone: "UTC", month: "long", year: "numeric" }).format(utc(iso));
export const periodoEmPalavras = (de: string, ate: string): string => (de === ate ? fData(de) : `${fData(de)} a ${fData(ate)}`);
export const ehMesInteiro = (de: string, ate: string): boolean => { const l = limites("mes", de); return l.de === de && l.ate === ate; };

export function tituloDoRelatorio(r: Pick<ItemRelatorio, "kind" | "periodo_inicio" | "periodo_fim">): string {
  if (ehMesInteiro(r.periodo_inicio, r.periodo_fim)) return `Leads de ${nomeDoMes(r.periodo_inicio)}`;
  return r.kind === "semanal" ? `Leads da semana de ${periodoEmPalavras(r.periodo_inicio, r.periodo_fim)}` : `Leads de ${periodoEmPalavras(r.periodo_inicio, r.periodo_fim)}`;
}

/** The filters of a report in words; `null` = every lead. An id that is not in the options any more is said as "um que não existe mais", never as a code. */
export function filtrosEmPalavras(f: FiltrosRelatorio, o: Opcoes | undefined): string | null {
  const nomes = (ids: string[] | undefined, lista: { id: string; label: string }[] | undefined) =>
    ids?.length ? ids.map((id) => lista?.find((x) => x.id === id)?.label ?? (o ? "um que não existe mais" : "…")).join(", ") : "";
  const partes = [
    ["Canal", nomes(f.canal_id, o?.canais)], ["Atendente", nomes(f.atendente_id, o?.atendentes)], ["Corretor", nomes(f.corretor_id, o?.corretores)],
    ["Negócio", f.transacao ? TRANSACOES[f.transacao] : ""], ["Temperatura", f.temperatura ? TEMPERATURAS[f.temperatura].rotulo : ""],
    ["Tipo", f.tipo_lead ? TIPOS[f.tipo_lead] : ""], ["Anúncio", f.plano ? PLANOS[f.plano] : ""], ["Imóvel", (f.imovel ?? []).join(", ")],
  ].filter(([, v]) => v).map(([k, v]) => `${k}: ${v}`);
  return partes.length ? partes.join(" · ") : null;
}

const CANAL_ENTREGA = { whatsapp: "WhatsApp", email: "E-mail" } as const;
const POR_QUE_NAO: Record<string, string> = {
  sem_destinatario: "não foi enviado porque não há ninguém para receber",
  sem_telefone: "não foi enviado para uma pessoa que está sem telefone",
  nao_configurado: "não foi enviado porque este envio ainda não está ligado no sistema",
  destinatarios_indisponiveis: "não foi enviado: não consegui ler quem recebe",
};
/** One line of the delivery history. `ok` only when it really left; a dry run is said as one. */
export function eventoEmPalavras(e: EventoRelatorio): { texto: string; tom: "ok" | "warn" | "err" | "muted" } {
  if (e.event_type === "relatorio_gerado") return { texto: "Relatório feito", tom: "muted" };
  const canal = e.canal ? CANAL_ENTREGA[e.canal] : "Envio";
  if (e.resultado === "enviado") return { texto: e.canal === "email" && e.data?.destinatarios ? `${canal}: enviado para ${e.data.destinatarios === 1 ? "1 pessoa" : `${e.data.destinatarios} pessoas`}` : `${canal}: enviado`, tom: "ok" };
  if (e.resultado === "simulado") return { texto: `${canal}: foi só um teste, ninguém recebeu`, tom: "warn" };
  if (e.event_type === "entrega_ignorada") return { texto: `${canal}: ${POR_QUE_NAO[e.resultado ?? ""] ?? "não foi enviado"}`, tom: "warn" };
  if (e.event_type === "entrega_falhou") return { texto: `${canal}: ${POR_QUE_NAO[e.resultado ?? ""] ?? "não foi enviado, deu erro no envio"}`, tom: "err" };
  return { texto: "Mudança registrada", tom: "muted" };
}

export const pct = (v: number): string => `${v > 0 ? "+" : ""}${v.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`;
/** "5 agora, 1 antes (+400%)": no percentage when there was nothing before. */
export const comparar = (agora: number, antes: number, variacao: number | null): string => `${antes} (agora ${agora}${variacao === null ? "" : `, ${pct(variacao)}`})`;

export const PARAMS_PADRAO = (): ParamsTabela => ({
  visao: "mes", ref: hojeIso(), de: "", ate: "", canal: "", atendente: "", corretor: "", transacao: "", temperatura: "", imovel: "", q: "", page: 1,
});
