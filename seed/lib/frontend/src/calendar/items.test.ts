import { describe, expect, it } from 'vitest';

import { applyCompletion, completionPatches, completionToast, eventAsTaskRow, eventToGridItem, groupByDay, previousStates, sortTasks, subtree, taskScheduleAt, taskToGridItems, taskWhenLabel } from './items';
import { FAKE_AGENDAS } from './api';
import type { Evento, Tarefa } from './types';
import { NOTIFICACOES_PADRAO, PERMISSOES_PADRAO } from './types';

const task = (p: Partial<Tarefa>): Tarefa => ({
  id: 't', lista_id: 'l', parent_id: null, titulo: 'T', detalhes: null, data: null, hora: null, prazo: null,
  concluida: false, concluida_em: null, estrela: false, estrela_em: null, posicao: 0, recorrencia: null, ...p,
});
const evento = (p: Partial<Evento>): Evento => ({
  id: 'e', agenda_id: 'cal-principal', titulo: 'Reunião', inicio: '2026-12-03T07:00:00-03:00', fim: '2026-12-03T08:00:00-03:00',
  dia_inteiro: false, fuso_horario: 'America/Sao_Paulo', recorrencia: null, convidados: [], permissoes: PERMISSOES_PADRAO,
  local: null, descricao: null, cor: null, disponibilidade: 'ocupado', visibilidade: 'padrao', notificacoes: NOTIFICACOES_PADRAO, link_video: null, ...p,
});
const tasksCal = FAKE_AGENDAS[1];

describe('task -> grid', () => {
  it('a timed task is a 30-min block on its day', () => {
    const [g] = taskToGridItems(task({ id: 'a', data: '2026-12-04', hora: '05:45' }), tasksCal);
    expect(g).toMatchObject({ kind: 'tarefa', day: '2026-12-04', allDay: false, start: 345, end: 375, cor: tasksCal.cor });
  });
  it('an untimed task sits in the all-day row; its deadline is a separate pale chip', () => {
    const items = taskToGridItems(task({ id: 'a', titulo: 'Relatório', data: '2026-12-03', prazo: '2026-12-04' }), tasksCal);
    expect(items.map((i) => [i.kind, i.day, i.allDay])).toEqual([['tarefa', '2026-12-03', true], ['prazo', '2026-12-04', true]]);
    expect(items[1].titulo).toBe('Data de conclusão: Relatório');
  });
  it('an undated task is not on the grid', () => {
    expect(taskToGridItems(task({}), tasksCal)).toEqual([]);
  });
  it('moving a task chip re-schedules date + time', () => {
    expect(taskScheduleAt('2026-12-05', 345)).toEqual({ data: '2026-12-05', hora: '05:45' });
  });
});

describe('event -> grid and event -> task row', () => {
  it('a timed event maps to minutes and calendar colour; guests flagged', () => {
    const g = eventToGridItem(evento({ convidados: [{ email: 'x@y.com', resposta: 'pendente' }] }), FAKE_AGENDAS);
    expect(g).toMatchObject({ kind: 'evento', allDay: false, cor: FAKE_AGENDAS[0].cor, hasGuests: true });
    expect(g.end - g.start).toBe(60);
  });
  it('an event appears as a read-only task row', () => {
    expect(eventAsTaskRow(evento({}), FAKE_AGENDAS)).toMatchObject({ eventoId: 'e', titulo: 'Reunião', data: '2026-12-03' });
  });
});

describe('completion cascade + undo', () => {
  const list = [task({ id: 'p' }), task({ id: 'c1', parent_id: 'p' }), task({ id: 'c2', parent_id: 'p', concluida: true, concluida_em: 'x' }), task({ id: 'g', parent_id: 'c1' })];
  it('completing a parent completes every open descendant', () => {
    const patches = completionPatches(list, 'p', true, 'now');
    expect(patches.map((p) => p.id)).toEqual(['p', 'c1', 'g']);
    expect(completionToast(patches.length, true)).toBe('3 tarefas concluídas');
    expect(completionToast(1, true)).toBe('Tarefa concluída');
  });
  it('undo restores the exact previous states', () => {
    const patches = completionPatches(list, 'p', true, 'now');
    const before = previousStates(list, patches);
    const after = applyCompletion(list, patches);
    expect(applyCompletion(after, before)).toEqual(list);
  });
  it('subtree is parent first (delete cascades)', () => {
    expect(subtree(list, 'p').map((t) => t.id)).toEqual(['p', 'c1', 'c2', 'g']);
  });
});

describe('ordering', () => {
  const list = [
    task({ id: 'a', titulo: 'b', posicao: 2, data: '2026-12-04' }),
    task({ id: 'b', titulo: 'a', posicao: 1, data: null, estrela: true, estrela_em: '2026-11-30' }),
    task({ id: 'c', titulo: 'c', posicao: 0, data: '2026-12-03', hora: '07:00' }),
  ];
  it('sorts by every mode', () => {
    expect(sortTasks(list, 'minha').map((t) => t.id)).toEqual(['c', 'b', 'a']);
    expect(sortTasks(list, 'data').map((t) => t.id)).toEqual(['c', 'a', 'b']);
    expect(sortTasks(list, 'titulo').map((t) => t.id)).toEqual(['b', 'a', 'c']);
    expect(sortTasks(list, 'estrela')[0].id).toBe('b');
  });
  it('groups by day with Hoje / Amanhã / Sem data headers and drops the date from the chip', () => {
    const groups = groupByDay(list, new Date(2026, 11, 3));
    expect(groups.map((g) => g.label)).toEqual(['Hoje', 'Amanhã', 'Sem data']);
    expect(taskWhenLabel(list[2], true)).toBe('07:00');
    expect(taskWhenLabel(list[2])).toBe('qui., 3 de dez., 07:00');
  });
});
