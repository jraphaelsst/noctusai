import { describe, expect, it } from 'vitest';

import { defaultCustomRule, defaultEndDate, describeRecurrence, presetKeyOf, recurrencePresets, toRRule, CUSTOM_DEFAULT_COUNT } from './recurrence';

const thu = new Date(2026, 11, 3); // quinta-feira, 3 de dezembro (1st Thursday)
const sat = new Date(2026, 11, 26); // último sábado? 26 = 4th Saturday

describe('recurrence presets are generated from the date', () => {
  it('labels', () => {
    expect(recurrencePresets(thu).map((p) => p.label)).toEqual([
      'Não se repete',
      'Todos os dias',
      'Semanal: cada quinta-feira',
      'Mensal na primeira quinta-feira',
      'Anual em 3 de dezembro',
      'Todos os dias da semana (segunda a sexta)',
      'Personalizar…',
    ]);
    expect(recurrencePresets(sat)[3].label).toBe('Mensal no quarto sábado');
    expect(recurrencePresets(new Date(2026, 11, 31))[3].label).toBe('Mensal na última quinta-feira');
  });
  it('round-trips a preset rule to its key', () => {
    for (const p of recurrencePresets(thu)) {
      if (p.key === 'personalizar') continue;
      expect(presetKeyOf(p.rule, thu)).toBe(p.key);
    }
  });
});

describe('custom rule', () => {
  it('defaults: weekly on the date weekday, ends never; +3 months; 13 occurrences', () => {
    expect(defaultCustomRule(thu)).toEqual({ freq: 'semanal', intervalo: 1, dias_semana: [4], termina: { tipo: 'nunca' } });
    expect(defaultEndDate(thu)).toBe('2027-03-03');
    expect(CUSTOM_DEFAULT_COUNT).toBe(13);
  });
  it('describes and serialises a custom rule', () => {
    const rule = { freq: 'semanal' as const, intervalo: 2, dias_semana: [1, 3], termina: { tipo: 'apos' as const, ocorrencias: 13 } };
    expect(presetKeyOf(rule, thu)).toBe('personalizar');
    expect(describeRecurrence(rule, thu)).toBe('A cada 2 semanas, em seg., qua., 13 vezes');
    expect(toRRule(rule)).toBe('RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE;COUNT=13');
    expect(toRRule(recurrencePresets(thu)[3].rule!)).toBe('RRULE:FREQ=MONTHLY;BYDAY=1TH');
  });
});
