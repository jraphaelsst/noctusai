/**
 * Calendar organ -- the custom recurrence dialog and the timezone dialog (spec §4).
 */
import * as React from 'react';

import { cn } from '../utils';
import { CUSTOM_DEFAULT_COUNT, defaultCustomRule, defaultEndDate, unitLabel, weekdayOrdinal } from './recurrence';
import { WEEKDAY_INITIALS, WEEKDAY_NAMES } from './time';
import type { Recurrence, RecurrenceFreq } from './types';
import { Modal, TextButton } from './ui';

const fld = 'h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring';

export function RecurrenceDialog({ open, date, value, onCancel, onDone }: { open: boolean; date: Date; value: Recurrence | null; onCancel: () => void; onDone: (r: Recurrence) => void }) {
  const [rule, setRule] = React.useState<Recurrence>(() => value ?? defaultCustomRule(date));
  const [endDate, setEndDate] = React.useState(() => (value?.termina.tipo === 'em' ? value.termina.data : defaultEndDate(date)));
  const [count, setCount] = React.useState(() => (value?.termina.tipo === 'apos' ? value.termina.ocorrencias : CUSTOM_DEFAULT_COUNT));
  React.useEffect(() => {
    if (!open) return;
    setRule(value ?? defaultCustomRule(date));
    setEndDate(value?.termina.tipo === 'em' ? value.termina.data : defaultEndDate(date));
    setCount(value?.termina.tipo === 'apos' ? value.termina.ocorrencias : CUSTOM_DEFAULT_COUNT);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const days = rule.dias_semana ?? [];
  const toggleDay = (d: number) => {
    const next = days.includes(d) ? days.filter((x) => x !== d) : [...days, d].sort();
    setRule({ ...rule, dias_semana: next.length ? next : [d] });
  };
  const done = () => {
    const termina = rule.termina.tipo === 'em' ? { tipo: 'em' as const, data: endDate } : rule.termina.tipo === 'apos' ? { tipo: 'apos' as const, ocorrencias: Math.max(1, count) } : rule.termina;
    const out: Recurrence = { ...rule, termina };
    if (out.freq !== 'semanal' && out.freq !== 'mensal') delete out.dias_semana;
    if (out.freq === 'mensal' && !out.ordinal_mes) delete out.dias_semana;
    onDone(out);
  };
  return (
    <Modal
      open={open}
      onOpenChange={(o) => !o && onCancel()}
      title="Recorrência personalizada"
      testId="agenda-recurrence-dialog"
      footer={
        <>
          <TextButton onClick={onCancel}>Cancelar</TextButton>
          <TextButton primary onClick={done}>
            Concluir
          </TextButton>
        </>
      }
    >
      <div className="space-y-4">
        <div className="flex items-center gap-2 text-sm">
          <span>Repetir a cada</span>
          <input type="number" min={1} max={99} aria-label="Intervalo" className={cn(fld, 'w-16')} value={rule.intervalo} onChange={(e) => setRule({ ...rule, intervalo: Math.max(1, Number(e.target.value) || 1) })} />
          <select
            aria-label="Unidade"
            className={fld}
            value={rule.freq}
            onChange={(e) => {
              const freq = e.target.value as RecurrenceFreq;
              setRule({ ...rule, freq, dias_semana: freq === 'semanal' ? rule.dias_semana ?? [date.getDay()] : freq === 'mensal' ? rule.dias_semana : undefined });
            }}
          >
            {(['diaria', 'semanal', 'mensal', 'anual'] as RecurrenceFreq[]).map((f) => (
              <option key={f} value={f}>
                {unitLabel(f, rule.intervalo)}
              </option>
            ))}
          </select>
        </div>
        {rule.freq === 'semanal' && (
          <fieldset>
            <legend className="mb-2 text-sm">Repetir</legend>
            <div className="flex gap-2">
              {WEEKDAY_INITIALS.map((ini, d) => (
                <button
                  key={d}
                  type="button"
                  aria-label={WEEKDAY_NAMES[d]}
                  aria-pressed={days.includes(d)}
                  onClick={() => toggleDay(d)}
                  className={cn('h-8 w-8 rounded-full text-xs font-medium', days.includes(d) ? 'bg-primary text-primary-foreground' : 'bg-muted text-foreground hover:bg-accent')}
                >
                  {ini}
                </button>
              ))}
            </div>
          </fieldset>
        )}
        {rule.freq === 'mensal' && (
          <select
            aria-label="Dia do mês"
            className={fld}
            value={rule.ordinal_mes ? 'ordinal' : 'dia'}
            onChange={(e) =>
              setRule(e.target.value === 'ordinal' ? { ...rule, ordinal_mes: weekdayOrdinal(date), dias_semana: [date.getDay()] } : { ...rule, ordinal_mes: undefined, dias_semana: undefined })
            }
          >
            <option value="dia">Mensal no dia {date.getDate()}</option>
            <option value="ordinal">Mensal no mesmo dia da semana ({WEEKDAY_NAMES[date.getDay()]})</option>
          </select>
        )}
        <fieldset className="space-y-2 text-sm">
          <legend className="mb-1">Termina em</legend>
          <label className="flex items-center gap-2">
            <input type="radio" name="termina" checked={rule.termina.tipo === 'nunca'} onChange={() => setRule({ ...rule, termina: { tipo: 'nunca' } })} />
            Nunca
          </label>
          <label className="flex items-center gap-2">
            <input type="radio" name="termina" checked={rule.termina.tipo === 'em'} onChange={() => setRule({ ...rule, termina: { tipo: 'em', data: endDate } })} />
            Em
            <input type="date" aria-label="Termina na data" className={fld} value={endDate} disabled={rule.termina.tipo !== 'em'} onChange={(e) => setEndDate(e.target.value)} />
          </label>
          <label className="flex items-center gap-2">
            <input type="radio" name="termina" checked={rule.termina.tipo === 'apos'} onChange={() => setRule({ ...rule, termina: { tipo: 'apos', ocorrencias: count } })} />
            Após
            <input type="number" min={1} aria-label="Número de ocorrências" className={cn(fld, 'w-20')} value={count} disabled={rule.termina.tipo !== 'apos'} onChange={(e) => setCount(Number(e.target.value) || 1)} />
            ocorrências
          </label>
        </fieldset>
      </div>
    </Modal>
  );
}

const ZONES = ['America/Sao_Paulo', 'America/Manaus', 'America/Cuiaba', 'America/Belem', 'America/Fortaleza', 'America/Recife', 'America/Bahia', 'America/Rio_Branco', 'America/Noronha', 'America/New_York', 'Europe/Lisbon', 'Europe/London', 'UTC'];

export function TimezoneDialog({ open, start, end, current, onCancel, onDone }: { open: boolean; start: string; end: string | null; current: string; onCancel: () => void; onDone: (start: string, end: string | null) => void }) {
  const [separate, setSeparate] = React.useState(!!end);
  const [s, setS] = React.useState(start);
  const [e, setE] = React.useState(end ?? start);
  React.useEffect(() => {
    if (!open) return;
    setSeparate(!!end);
    setS(start);
    setE(end ?? start);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const zones = Array.from(new Set([current, start, ...(end ? [end] : []), ...ZONES]));
  return (
    <Modal
      open={open}
      onOpenChange={(o) => !o && onCancel()}
      title="Fuso horário do evento"
      testId="agenda-timezone-dialog"
      footer={
        <>
          <TextButton onClick={onCancel}>Cancelar</TextButton>
          <TextButton primary onClick={() => onDone(s, separate ? e : null)}>
            OK
          </TextButton>
        </>
      }
    >
      <div className="space-y-3 text-sm">
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={separate} onChange={(ev) => setSeparate(ev.target.checked)} />
          Usar fusos horários de início e de término separados
        </label>
        <label className="block">
          <span className="mb-1 block text-muted-foreground">Fuso horário de início</span>
          <select className={cn(fld, 'w-full')} value={s} onChange={(ev) => setS(ev.target.value)}>
            {zones.map((z) => (
              <option key={z} value={z}>
                {z.replace(/_/g, ' ')}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-1 block text-muted-foreground">Fuso horário de término</span>
          <select className={cn(fld, 'w-full')} value={separate ? e : s} disabled={!separate} onChange={(ev) => setE(ev.target.value)}>
            {zones.map((z) => (
              <option key={z} value={z}>
                {z.replace(/_/g, ' ')}
              </option>
            ))}
          </select>
        </label>
        <button type="button" className="text-primary hover:underline" onClick={() => { setS(current); setE(current); }}>
          Usar fuso horário atual
        </button>
      </div>
    </Modal>
  );
}
