/**
 * Calendar organ -- recurrence presets, the custom rule defaults, labels and RRULE serialisation (spec §4).
 *
 * Presets are generated FROM the selected date: "Semanal: cada quinta-feira", "Mensal na primeira quinta-feira",
 * "Anual em 3 de dezembro". The custom dialog defaults to: every 1 week on the date's weekday, ends never; the
 * "Em" date defaults to start + 3 months, "Após" to 13 occurrences.
 */
import { addMonths, MONTH_NAMES, WEEKDAY_NAMES, ymd } from './time';
import type { Recurrence, RecurrenceFreq } from './types';

export type RecurrencePresetKey = 'nunca' | 'diaria' | 'semanal' | 'mensal' | 'anual' | 'dias_uteis' | 'personalizar';

export interface RecurrencePreset {
  key: RecurrencePresetKey;
  label: string;
  /** null = no repeat ("Não se repete") or "Personalizar…" (opens the dialog). */
  rule: Recurrence | null;
}

export const CUSTOM_DEFAULT_COUNT = 13;
export const CUSTOM_DEFAULT_END_MONTHS = 3;

const NEVER = { tipo: 'nunca' } as const;
const MASCULINE_WEEKDAYS = new Set([0, 6]); // domingo, sábado

/** 1..4 = nth weekday of the month; 5th week -> -1 (last). */
export function weekdayOrdinal(d: Date): number {
  const n = Math.ceil(d.getDate() / 7);
  return n >= 5 ? -1 : n;
}

const ORDINALS_F = { 1: 'primeira', 2: 'segunda', 3: 'terceira', 4: 'quarta', [-1]: 'última' } as Record<number, string>;
const ORDINALS_M = { 1: 'primeiro', 2: 'segundo', 3: 'terceiro', 4: 'quarto', [-1]: 'último' } as Record<number, string>;

/** "na primeira quinta-feira" / "no último sábado". */
export function ordinalWeekdayPhrase(ordinal: number, weekday: number): string {
  const masc = MASCULINE_WEEKDAYS.has(weekday);
  return `${masc ? 'no' : 'na'} ${(masc ? ORDINALS_M : ORDINALS_F)[ordinal]} ${WEEKDAY_NAMES[weekday]}`;
}

export function recurrencePresets(date: Date): RecurrencePreset[] {
  const wd = date.getDay();
  const ordinal = weekdayOrdinal(date);
  return [
    { key: 'nunca', label: 'Não se repete', rule: null },
    { key: 'diaria', label: 'Todos os dias', rule: { freq: 'diaria', intervalo: 1, termina: NEVER } },
    { key: 'semanal', label: `Semanal: cada ${WEEKDAY_NAMES[wd]}`, rule: { freq: 'semanal', intervalo: 1, dias_semana: [wd], termina: NEVER } },
    {
      key: 'mensal',
      label: `Mensal ${ordinalWeekdayPhrase(ordinal, wd)}`,
      rule: { freq: 'mensal', intervalo: 1, dias_semana: [wd], ordinal_mes: ordinal, termina: NEVER },
    },
    { key: 'anual', label: `Anual em ${date.getDate()} de ${MONTH_NAMES[date.getMonth()]}`, rule: { freq: 'anual', intervalo: 1, termina: NEVER } },
    { key: 'dias_uteis', label: 'Todos os dias da semana (segunda a sexta)', rule: { freq: 'semanal', intervalo: 1, dias_semana: [1, 2, 3, 4, 5], termina: NEVER } },
    { key: 'personalizar', label: 'Personalizar…', rule: null },
  ];
}

/** The custom dialog's starting rule for a date. */
export function defaultCustomRule(date: Date): Recurrence {
  return { freq: 'semanal', intervalo: 1, dias_semana: [date.getDay()], termina: NEVER };
}

export function defaultEndDate(date: Date): string {
  return ymd(addMonths(date, CUSTOM_DEFAULT_END_MONTHS));
}

const sameDays = (a?: number[], b?: number[]) => [...(a ?? [])].sort().join(',') === [...(b ?? [])].sort().join(',');

/** Which preset a rule is (for the dropdown's selected value); `personalizar` when it matches none. */
export function presetKeyOf(rule: Recurrence | null, date: Date): RecurrencePresetKey {
  if (!rule) return 'nunca';
  if (rule.termina.tipo !== 'nunca' || rule.intervalo !== 1) return 'personalizar';
  for (const p of recurrencePresets(date)) {
    if (!p.rule) continue;
    if (p.rule.freq === rule.freq && sameDays(p.rule.dias_semana, rule.dias_semana) && p.rule.ordinal_mes === rule.ordinal_mes) return p.key;
  }
  return 'personalizar';
}

const UNIT: Record<RecurrenceFreq, [string, string]> = {
  diaria: ['dia', 'dias'],
  semanal: ['semana', 'semanas'],
  mensal: ['mês', 'meses'],
  anual: ['ano', 'anos'],
};

export function unitLabel(freq: RecurrenceFreq, n: number): string {
  return UNIT[freq][n === 1 ? 0 : 1];
}

/** Human label of any rule ("Não se repete", a preset label, or "A cada 2 semanas em seg., qua., 13 vezes"). */
export function describeRecurrence(rule: Recurrence | null, date: Date): string {
  const key = presetKeyOf(rule, date);
  if (key !== 'personalizar') return recurrencePresets(date).find((p) => p.key === key)!.label;
  const r = rule!;
  const every = r.intervalo === 1 ? `Toda ${r.freq === 'semanal' ? 'semana' : unitLabel(r.freq, 1)}` : `A cada ${r.intervalo} ${unitLabel(r.freq, r.intervalo)}`;
  const parts = [every];
  if (r.freq === 'semanal' && r.dias_semana?.length) {
    parts.push(`em ${r.dias_semana.map((d) => WEEKDAY_NAMES[d].slice(0, 3) + '.').join(', ')}`);
  }
  if (r.freq === 'mensal' && r.ordinal_mes && r.dias_semana?.length) parts.push(ordinalWeekdayPhrase(r.ordinal_mes, r.dias_semana[0]));
  if (r.termina.tipo === 'em') {
    const [y, m, d] = r.termina.data.split('-').map(Number);
    parts.push(`até ${d} de ${MONTH_NAMES[m - 1]} de ${y}`);
  }
  if (r.termina.tipo === 'apos') parts.push(`${r.termina.ocorrencias} ${r.termina.ocorrencias === 1 ? 'vez' : 'vezes'}`);
  return parts.join(', ');
}

const RR_FREQ: Record<RecurrenceFreq, string> = { diaria: 'DAILY', semanal: 'WEEKLY', mensal: 'MONTHLY', anual: 'YEARLY' };
const RR_DAY = ['SU', 'MO', 'TU', 'WE', 'TH', 'FR', 'SA'];

/** RFC 5545 RRULE (for exports / the backend's expansion). */
export function toRRule(rule: Recurrence): string {
  const parts = [`FREQ=${RR_FREQ[rule.freq]}`];
  if (rule.intervalo > 1) parts.push(`INTERVAL=${rule.intervalo}`);
  if (rule.freq === 'semanal' && rule.dias_semana?.length) parts.push(`BYDAY=${[...rule.dias_semana].sort().map((d) => RR_DAY[d]).join(',')}`);
  if (rule.freq === 'mensal' && rule.ordinal_mes && rule.dias_semana?.length) parts.push(`BYDAY=${rule.ordinal_mes}${RR_DAY[rule.dias_semana[0]]}`);
  if (rule.termina.tipo === 'em') parts.push(`UNTIL=${rule.termina.data.replace(/-/g, '')}T235959Z`);
  if (rule.termina.tipo === 'apos') parts.push(`COUNT=${rule.termina.ocorrencias}`);
  return `RRULE:${parts.join(';')}`;
}
