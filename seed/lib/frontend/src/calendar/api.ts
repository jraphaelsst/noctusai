/**
 * Calendar organ -- the `AgendaApi` seam: Protocol (interface) + Real (REST over the seed `ApiClient`) + Fake
 * (in-memory, for tests and local previews) + factory.
 *
 * The REST paths follow the backend slice's `/api/agenda/*` + `/api/tarefas/*` routers.
 * NOC-REMEDIATE[agenda-rest-contract]: paths/shapes below are the frontend's reading of the slice brief; align them
 * with the backend contract when it lands (only this file changes -- the hooks and UI speak `AgendaApi`). — 2026-11-30
 */
import type { ApiClient } from '../api';
import { applyCompletion, completionPatches, subtree } from './items';
import type {
  Agenda,
  AgendaConfig,
  Contato,
  EnvioConvidados,
  Evento,
  EventoInput,
  ListaTarefas,
  OrigemTarefa,
  Tarefa,
  TarefaInput,
} from './types';
import { AGENDA_CONFIG_PADRAO } from './types';

export interface AgendaApi {
  getConfig(): Promise<AgendaConfig>;
  listAgendas(): Promise<Agenda[]>;
  updateAgenda(id: string, patch: Partial<Pick<Agenda, 'visivel' | 'cor' | 'nome'>>): Promise<Agenda>;
  /** Events overlapping [from, to) (`YYYY-MM-DD`, `to` exclusive). Recurring events come expanded. */
  listEventos(from: string, to: string): Promise<Evento[]>;
  createEvento(input: EventoInput, opts?: { envio?: EnvioConvidados }): Promise<Evento>;
  updateEvento(id: string, patch: Partial<EventoInput>, opts?: { envio?: EnvioConvidados; acao?: 'movido' | 'redimensionado' | 'editado' }): Promise<Evento>;
  deleteEvento(id: string, opts?: { envio?: EnvioConvidados }): Promise<void>;
  /** Undo of a delete (from the Lixeira). */
  restoreEvento(id: string): Promise<Evento>;
  listListas(): Promise<ListaTarefas[]>;
  createLista(nome: string): Promise<ListaTarefas>;
  updateLista(id: string, patch: Partial<Pick<ListaTarefas, 'nome' | 'ordem'>>): Promise<ListaTarefas>;
  listTarefas(): Promise<Tarefa[]>;
  createTarefa(input: TarefaInput, opts?: { origem?: OrigemTarefa }): Promise<Tarefa>;
  updateTarefa(id: string, patch: Partial<TarefaInput>): Promise<Tarefa>;
  /** Complete (cascades to subtasks) / re-open. Returns every row that changed. */
  setConcluida(id: string, concluida: boolean, opts?: { origem?: OrigemTarefa }): Promise<Tarefa[]>;
  /** Exact restore of completion states (Undo). */
  restoreConclusao(states: { id: string; concluida: boolean; concluida_em: string | null }[]): Promise<Tarefa[]>;
  /** Deletes the task and its subtasks; returns the deleted ids. */
  deleteTarefa(id: string): Promise<{ ids: string[] }>;
  restoreTarefas(ids: string[]): Promise<Tarefa[]>;
  searchContatos(q: string): Promise<Contato[]>;
}

export type AgendaHttp = Pick<ApiClient, 'get' | 'post' | 'patch' | 'delete'>;

export interface RestAgendaApiOptions {
  agendaBase?: string;
  tarefasBase?: string;
}

const unwrap = <T,>(r: T | { data: T }): T => (r && typeof r === 'object' && 'data' in (r as object) && !Array.isArray(r) ? (r as { data: T }).data : (r as T));

export function createRestAgendaApi(http: AgendaHttp, options: RestAgendaApiOptions = {}): AgendaApi {
  const A = options.agendaBase ?? '/api/agenda';
  const T = options.tarefasBase ?? '/api/tarefas';
  const get = async <R,>(p: string, params?: Record<string, unknown>) => unwrap<R>(await http.get(p, params));
  const post = async <R,>(p: string, body?: unknown) => unwrap<R>(await http.post(p, body));
  const patch = async <R,>(p: string, body?: unknown) => unwrap<R>(await http.patch(p, body));
  return {
    getConfig: () => get<AgendaConfig>(`${A}/config`),
    listAgendas: () => get<Agenda[]>(`${A}/agendas`),
    updateAgenda: (id, p) => patch<Agenda>(`${A}/agendas/${id}`, p),
    listEventos: (from, to) => get<Evento[]>(`${A}/eventos`, { de: from, ate: to }),
    createEvento: (input, o) => post<Evento>(`${A}/eventos`, { ...input, envio: o?.envio ?? null }),
    updateEvento: (id, p, o) => patch<Evento>(`${A}/eventos/${id}`, { ...p, envio: o?.envio ?? null, acao: o?.acao ?? 'editado' }),
    deleteEvento: async (id, o) => {
      await http.delete(`${A}/eventos/${id}`, { envio: o?.envio ?? null });
    },
    restoreEvento: (id) => post<Evento>(`${A}/eventos/${id}/restaurar`),
    listListas: () => get<ListaTarefas[]>(`${T}/listas`),
    createLista: (nome) => post<ListaTarefas>(`${T}/listas`, { nome }),
    updateLista: (id, p) => patch<ListaTarefas>(`${T}/listas/${id}`, p),
    listTarefas: () => get<Tarefa[]>(T),
    createTarefa: (input, o) => post<Tarefa>(T, { ...input, origem: o?.origem ?? 'painel' }),
    updateTarefa: (id, p) => patch<Tarefa>(`${T}/${id}`, p),
    setConcluida: (id, concluida, o) => post<Tarefa[]>(`${T}/${id}/conclusao`, { concluida, origem: o?.origem ?? 'painel' }),
    restoreConclusao: (states) => post<Tarefa[]>(`${T}/conclusao/restaurar`, { estados: states }),
    deleteTarefa: async (id) => unwrap<{ ids: string[] }>(await http.delete(`${T}/${id}`)),
    restoreTarefas: (ids) => post<Tarefa[]>(`${T}/restaurar`, { ids }),
    searchContatos: (q) => get<Contato[]>(`${A}/contatos`, { q }),
  };
}

// ---- Fake ----------------------------------------------------------------------------------------

export interface FakeAgendaSeed {
  config?: Partial<AgendaConfig>;
  agendas?: Agenda[];
  eventos?: Evento[];
  listas?: ListaTarefas[];
  tarefas?: Tarefa[];
  contatos?: Contato[];
}

export interface FakeAgendaApi extends AgendaApi {
  /** Every write, in order (tests assert "Não enviar sends nothing"). */
  calls: { method: string; args: unknown[] }[];
  state: { eventos: Evento[]; tarefas: Tarefa[]; trash: Evento[]; tarefasTrash: Tarefa[] };
}

export const FAKE_AGENDAS: Agenda[] = [
  { id: 'cal-principal', nome: 'Minha agenda', cor: 'hsl(var(--chart-1))', tipo: 'eventos', visivel: true, propria: true },
  { id: 'cal-tarefas', nome: 'Tarefas', cor: 'hsl(var(--chart-6))', tipo: 'tarefas', visivel: true, propria: true },
];

export const FAKE_LISTAS: ListaTarefas[] = [{ id: 'lista-padrao', nome: 'Minhas tarefas', padrao: true, ordem: 'minha' }];

export function createFakeAgendaApi(seed: FakeAgendaSeed = {}): FakeAgendaApi {
  let n = 0;
  const id = (p: string) => `${p}-${(n += 1)}`;
  const clone = <X,>(x: X): X => JSON.parse(JSON.stringify(x));
  const config: AgendaConfig = { ...AGENDA_CONFIG_PADRAO, ...seed.config };
  const agendas = clone(seed.agendas ?? FAKE_AGENDAS);
  const listas = clone(seed.listas ?? FAKE_LISTAS);
  const contatos = clone(seed.contatos ?? []);
  const state = { eventos: clone(seed.eventos ?? []), tarefas: clone(seed.tarefas ?? []), trash: [] as Evento[], tarefasTrash: [] as Tarefa[] };
  const calls: FakeAgendaApi['calls'] = [];
  const log = (method: string, ...args: unknown[]) => calls.push({ method, args });
  const ok = <X,>(x: X) => Promise.resolve(clone(x));
  const must = <X extends { id: string }>(list: X[], key: string): X => {
    const hit = list.find((x) => x.id === key);
    if (!hit) throw new Error(`não encontrado: ${key}`);
    return hit;
  };

  return {
    calls,
    state,
    getConfig: () => ok(config),
    listAgendas: () => ok(agendas),
    async updateAgenda(key, p) {
      log('updateAgenda', key, p);
      Object.assign(must(agendas, key), p);
      return ok(must(agendas, key));
    },
    listEventos: (from, to) => ok(state.eventos.filter((e) => e.inicio.slice(0, 10) < to && e.fim.slice(0, 10) >= from)),
    async createEvento(input, o) {
      log('createEvento', input, o);
      const e: Evento = { ...clone(input), id: id('evt') };
      state.eventos.push(e);
      return ok(e);
    },
    async updateEvento(key, p, o) {
      log('updateEvento', key, p, o);
      Object.assign(must(state.eventos, key), clone(p));
      return ok(must(state.eventos, key));
    },
    async deleteEvento(key, o) {
      log('deleteEvento', key, o);
      const e = must(state.eventos, key);
      state.eventos = state.eventos.filter((x) => x.id !== key);
      state.trash.push(e);
    },
    async restoreEvento(key) {
      log('restoreEvento', key);
      const e = must(state.trash, key);
      state.trash = state.trash.filter((x) => x.id !== key);
      state.eventos.push(e);
      return ok(e);
    },
    listListas: () => ok(listas),
    async createLista(nome) {
      log('createLista', nome);
      const l: ListaTarefas = { id: id('lista'), nome, padrao: false, ordem: 'minha' };
      listas.push(l);
      return ok(l);
    },
    async updateLista(key, p) {
      log('updateLista', key, p);
      Object.assign(must(listas, key), p);
      return ok(must(listas, key));
    },
    listTarefas: () => ok(state.tarefas),
    async createTarefa(input, o) {
      log('createTarefa', input, o);
      const t: Tarefa = { estrela_em: null, ...clone(input), id: id('tarefa'), concluida: false, concluida_em: null };
      state.tarefas.push(t);
      return ok(t);
    },
    async updateTarefa(key, p) {
      log('updateTarefa', key, p);
      Object.assign(must(state.tarefas, key), clone(p));
      return ok(must(state.tarefas, key));
    },
    async setConcluida(key, concluida, o) {
      log('setConcluida', key, concluida, o);
      const patches = completionPatches(state.tarefas, key, concluida, new Date().toISOString());
      state.tarefas = applyCompletion(state.tarefas, patches);
      return ok(state.tarefas.filter((t) => patches.some((p) => p.id === t.id)));
    },
    async restoreConclusao(states) {
      log('restoreConclusao', states);
      state.tarefas = applyCompletion(state.tarefas, states);
      return ok(state.tarefas.filter((t) => states.some((p) => p.id === t.id)));
    },
    async deleteTarefa(key) {
      log('deleteTarefa', key);
      const gone = subtree(state.tarefas, key);
      const ids = gone.map((t) => t.id);
      state.tarefas = state.tarefas.filter((t) => !ids.includes(t.id));
      state.tarefasTrash.push(...gone);
      return ok({ ids });
    },
    async restoreTarefas(ids) {
      log('restoreTarefas', ids);
      const back = state.tarefasTrash.filter((t) => ids.includes(t.id));
      state.tarefasTrash = state.tarefasTrash.filter((t) => !ids.includes(t.id));
      state.tarefas.push(...back);
      return ok(back);
    },
    searchContatos: (q) => {
      const s = q.trim().toLowerCase();
      return ok(s ? contatos.filter((c) => c.nome.toLowerCase().includes(s) || c.email.toLowerCase().includes(s)) : []);
    },
  };
}
