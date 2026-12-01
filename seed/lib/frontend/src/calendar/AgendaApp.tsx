/**
 * `<AgendaApp/>` -- the Agenda + Tarefas organ shell (spec §1): top bar, left rail (Criar, mini-month, calendars),
 * the main canvas (day / week / 4-day / month / schedule / year, or the full editor, or the Tarefas full view), the
 * right icon strip and the Tarefas side panel (pushes the canvas). Owns the draft, the popovers, the guest-email
 * question, the undo controller and the keyboard shortcuts. Router-agnostic: the host passes `state` /
 * `onStateChange` (social-wiring maps them onto the URL so reload / back restore the view and date).
 */
import { CalendarDays, CheckSquare, ChevronDown, ChevronLeft, ChevronRight, HelpCircle, ListTodo, Menu, Plus } from 'lucide-react';
import * as React from 'react';

import { RetryableError } from '../components/RetryableError';
import { cn } from '../utils';
import type { AgendaApi } from './api';
import { EventDetailPopover, TaskDetailPopover } from './Details';
import { draftFromEvento, draftFromTarefa, draftToEventoInput, draftToTarefaInput, guestsToNotify, newDraft, type Draft, type DraftDefaults } from './draft';
import { EventEditor } from './EventEditor';
import { GuestNotifyDialog, type ContactActionRender, type GuestPrompt } from './Guests';
import { createAgendaHooks } from './hooks';
import { completionPatches, completionToast, eventAsTaskRow, eventToGridItem, previousStates, subtree, taskScheduleAt, taskToGridItems, type GridItem } from './items';
import { QuickCreate } from './QuickCreate';
import { resolveShortcut } from './shortcuts';
import { TasksFullView, TasksPanel, type TaskActions } from './Tasks';
import { TimeGrid } from './TimeGrid';
import { DAY_MINUTES, isoWeek, parseYmd, periodTitle, shiftPeriod, startOfDay, toIso, viewDays, viewRange, ymd, type MinuteRange } from './time';
import { AGENDA_CONFIG_PADRAO, type AgendaMode, type AgendaView, type EnvioConvidados, type Evento, type EventoInput, type OrigemTarefa, type Tarefa } from './types';
import { createUndoController, type ToastPlace } from './undo';
import { IconButton, Modal, PillTabs, ShortcutsDialog, Snackbar, TextButton, type AnchorRect } from './ui';
import { MiniMonth, MonthView, ScheduleView, YearView } from './Views';

export interface AgendaAppState {
  view: AgendaView;
  /** Anchor date `YYYY-MM-DD`. */
  date: string;
  mode: AgendaMode;
}

export interface AgendaAppProps {
  api: AgendaApi;
  /** Controlled view state (the host maps it to the URL). Uncontrolled when omitted. */
  state?: Partial<AgendaAppState>;
  onStateChange?: (s: AgendaAppState) => void;
  /** The signed-in user (organiser row of new events, "Você vai?" matching). */
  organizer?: { email: string; nome?: string | null } | null;
  /** Slot on every guest/contact row (e.g. a WhatsApp chat button). */
  renderContactAction?: ContactActionRender;
  onOpenSettings?: () => void;
  /** Test clock. */
  now?: () => Date;
  title?: string;
}

export const VIEW_OPTIONS: { view: AgendaView; label: string; key: string }[] = [
  { view: 'dia', label: 'Dia', key: 'D' },
  { view: 'semana', label: 'Semana', key: 'W' },
  { view: 'mes', label: 'Mês', key: 'M' },
  { view: 'ano', label: 'Ano', key: 'Y' },
  { view: 'programacao', label: 'Programação', key: 'A' },
  { view: '4dias', label: '4 dias', key: 'X' },
];

type Popover =
  | { kind: 'quick'; anchor: AnchorRect | null }
  | { kind: 'evento'; id: string; anchor: AnchorRect | null }
  | { kind: 'tarefa'; id: string; anchor: AnchorRect | null }
  | null;

interface PendingAsk {
  kind: GuestPrompt;
  run: (envio: EnvioConvidados) => void;
}

const eventoToInput = (e: Evento): EventoInput => {
  const { id: _id, ...rest } = e;
  void _id;
  return rest;
};

const failMsg = 'Não foi possível salvar. Verifique a conexão e tente de novo.';

export function AgendaApp({ api, state, onStateChange, organizer = null, renderContactAction, onOpenSettings, now: clock, title = 'Agenda' }: AgendaAppProps) {
  const hooks = React.useMemo(() => createAgendaHooks(api), [api]);
  const undo = React.useMemo(() => createUndoController(), []);
  const getNow = React.useCallback(() => (clock ? clock() : new Date()), [clock]);
  const [now, setNow] = React.useState(getNow);
  React.useEffect(() => {
    // Now-line clock only (no network). poll-budget: 30 s; 0 calls/tick; worst 0/day per open tab; hidden=runs
    const h = setInterval(() => setNow(getNow()), 30_000);
    return () => clearInterval(h);
  }, [getNow]);

  // ---- view state (controlled or local) ----
  const [local, setLocal] = React.useState<AgendaAppState>(() => ({ view: 'semana', date: ymd(getNow()), mode: 'agenda' }));
  const cur: AgendaAppState = { view: state?.view ?? local.view, date: state?.date ?? local.date, mode: state?.mode ?? local.mode };
  const setCur = (p: Partial<AgendaAppState>) => {
    const next = { ...cur, ...p };
    setLocal(next);
    onStateChange?.(next);
  };
  const anchor = parseYmd(cur.date);
  const [toggles, setToggles] = React.useState({ fins: true, recusados: true, concluidas: true, tarefas: true });
  const [rail, setRail] = React.useState(true);
  const [panel, setPanel] = React.useState(false);
  const [help, setHelp] = React.useState(false);
  const [goto, setGoto] = React.useState(false);
  const [viewMenu, setViewMenu] = React.useState(false);
  const [createMenu, setCreateMenu] = React.useState(false);

  // ---- data ----
  const configQ = hooks.useAgendaConfig();
  const config = configQ.data ?? AGENDA_CONFIG_PADRAO;
  const agendasQ = hooks.useAgendas();
  const agendas = React.useMemo(() => agendasQ.data ?? [], [agendasQ.data]);
  const range = viewRange(cur.view, anchor, toggles.fins);
  const eventosQ = hooks.useEventos(range.from, range.to);
  const listasQ = hooks.useListas();
  const listas = React.useMemo(() => listasQ.data ?? [], [listasQ.data]);
  const tarefasQ = hooks.useTarefas();
  const tarefas = React.useMemo(() => tarefasQ.data ?? [], [tarefasQ.data]);
  const eventos = React.useMemo(() => eventosQ.data ?? [], [eventosQ.data]);

  const visible = new Set(agendas.filter((a) => a.visivel).map((a) => a.id));
  const tasksAgenda = agendas.find((a) => a.tipo === 'tarefas');
  const items: GridItem[] = React.useMemo(() => {
    const ev = eventos.filter((e) => visible.has(e.agenda_id) && (toggles.recusados || !e.recusado)).map((e) => eventToGridItem(e, agendas));
    const tk = tasksAgenda && tasksAgenda.visivel && toggles.tarefas ? tarefas.filter((t) => toggles.concluidas || !t.concluida).flatMap((t) => taskToGridItems(t, tasksAgenda)) : [];
    return [...ev, ...tk];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [eventos, tarefas, agendas, toggles]);

  // ---- writes ----
  const createEvento = hooks.useCreateEvento();
  const updateEvento = hooks.useUpdateEvento();
  const deleteEvento = hooks.useDeleteEvento();
  const restoreEvento = hooks.useRestoreEvento();
  const createTarefa = hooks.useCreateTarefa();
  const updateTarefa = hooks.useUpdateTarefa();
  const setConcluida = hooks.useSetConcluida();
  const restoreConclusao = hooks.useRestoreConclusao();
  const deleteTarefa = hooks.useDeleteTarefa();
  const restoreTarefas = hooks.useRestoreTarefas();
  const updateAgenda = hooks.useUpdateAgenda();
  const createLista = hooks.useCreateLista();
  const updateLista = hooks.useUpdateLista();

  const fail = (place: ToastPlace = 'canvas') => () => undo.show({ message: failMsg, place });

  // ---- draft / popovers / editor ----
  const defaults: DraftDefaults = {
    agendaId: agendas.find((a) => a.tipo === 'eventos' && a.propria)?.id ?? '',
    listaId: listas.find((l) => l.padrao)?.id ?? listas[0]?.id ?? '',
    timeZone: config.fuso_horario,
  };
  const [draft, setDraft] = React.useState<Draft | null>(null);
  const [popover, setPopover] = React.useState<Popover>(null);
  const [editor, setEditor] = React.useState<Draft | null>(null);
  const [ask, setAsk] = React.useState<PendingAsk | null>(null);
  const [selected, setSelected] = React.useState<string | null>(null);
  const draftRef = React.useRef<HTMLDivElement>(null);
  const closedAt = React.useRef(0);

  const closePopover = () => {
    closedAt.current = Date.now();
    setPopover(null);
    setDraft(null);
  };

  const startDraft = (day: string, r: MinuteRange, allDay: boolean, at: AnchorRect | null) => {
    // A press that just closed a popover only discards it (no new draft).
    if (Date.now() - closedAt.current < 400) return;
    const s = allDay ? 9 * 60 : r.start;
    const e = allDay ? 10 * 60 : r.end;
    setDraft(newDraft(day, s, e, allDay, defaults));
    setPopover({ kind: 'quick', anchor: at });
  };

  const askGuests = (kind: GuestPrompt, run: (envio: EnvioConvidados) => void) => setAsk({ kind, run });

  const ensureTasksVisible = (): boolean => {
    if (tasksAgenda && !tasksAgenda.visivel) {
      updateAgenda.mutate({ id: tasksAgenda.id, patch: { visivel: true } });
      return true;
    }
    return false;
  };

  const createTask = (input: Parameters<typeof createTarefa.mutate>[0]['input'], origem: OrigemTarefa, place: ToastPlace) => {
    const revealed = ensureTasksVisible();
    createTarefa.mutate(
      { input, origem },
      {
        onSuccess: () => undo.show({ message: revealed ? 'Tarefa criada. A agenda Tarefas foi reativada para mostrá-la.' : 'Tarefa criada', place }),
        onError: fail(place),
      },
    );
  };

  const saveDraft = (d: Draft, origem: OrigemTarefa = 'grade') => {
    if (d.kind === 'tarefa') {
      const input = draftToTarefaInput(d);
      if (d.id) {
        updateTarefa.mutate({ id: d.id, patch: input }, { onSuccess: () => undo.show({ message: 'Tarefa atualizada' }), onError: fail() });
      } else {
        createTask({ ...input, posicao: -Date.now() }, origem, 'canvas');
      }
      setEditor(null);
      closePopover();
      return;
    }
    const input = draftToEventoInput(d);
    const before = d.id ? eventos.find((e) => e.id === d.id) : undefined;
    const run = (envio?: EnvioConvidados) => {
      setEditor(null);
      closePopover();
      if (d.id && before) {
        updateEvento.mutate(
          { id: d.id, patch: input, before, envio, acao: 'editado' },
          {
            onSuccess: (saved) =>
              undo.show({ message: 'Evento salvo', undo: () => updateEvento.mutateAsync({ id: saved.id, patch: eventoToInput(before), before: saved, envio: 'nao_enviar', acao: 'editado' }) }),
            onError: fail(),
          },
        );
      } else {
        createEvento.mutate(
          { input, envio },
          {
            onSuccess: (saved) => undo.show({ message: 'Evento salvo', undo: () => deleteEvento.mutateAsync({ id: saved.id, envio: 'nao_enviar' }) }),
            onError: fail(),
          },
        );
      }
    };
    if (guestsToNotify(d.convidados).length > 0) askGuests(d.id ? 'atualizacao' : 'convite', run);
    else run();
  };

  const moveOrResize = (it: GridItem, day: string, r: MinuteRange, acao: 'movido' | 'redimensionado') => {
    if (it.kind === 'tarefa' && it.tarefa) {
      updateTarefa.mutate({ id: it.tarefa.id, patch: taskScheduleAt(day, r.start) }, { onSuccess: () => undo.show({ message: 'Tarefa atualizada' }), onError: fail() });
      return;
    }
    const before = it.evento;
    if (!before) return;
    const d = parseYmd(day);
    const patch = { inicio: toIso(d, r.start), fim: toIso(d, Math.min(DAY_MINUTES, r.end)) };
    const run = (envio?: EnvioConvidados) =>
      updateEvento.mutate(
        { id: before.id, patch, before, envio, acao },
        {
          onSuccess: (saved) =>
            undo.show({ message: 'Evento atualizado', undo: () => updateEvento.mutateAsync({ id: saved.id, patch: { inicio: before.inicio, fim: before.fim }, before: saved, envio: 'nao_enviar', acao }) }),
          onError: fail(),
        },
      );
    // With guests the card stays at its OLD place until answered; "Cancelar" writes nothing.
    if (guestsToNotify(before.convidados).length > 0) askGuests('atualizacao', run);
    else run();
  };

  const removeEvento = (e: Evento) => {
    const run = (envio?: EnvioConvidados) => {
      closePopover();
      setSelected(null);
      deleteEvento.mutate(
        { id: e.id, envio },
        { onSuccess: () => undo.show({ message: 'Evento excluído', undo: () => restoreEvento.mutateAsync({ id: e.id, snapshot: e }) }), onError: fail() },
      );
    };
    if (guestsToNotify(e.convidados).length > 0) askGuests('cancelamento', run);
    else run();
  };

  const toggleTask = (t: Tarefa, origem: OrigemTarefa, place: ToastPlace = 'canvas') => {
    const done = !t.concluida;
    const patches = completionPatches(tarefas, t.id, done, new Date().toISOString());
    const prev = previousStates(tarefas, patches);
    setConcluida.mutate(
      { id: t.id, concluida: done, origem },
      {
        onSuccess: () =>
          undo.show({ message: completionToast(patches.length, done), place, undo: () => restoreConclusao.mutateAsync({ states: prev }), undoneMessage: completionToast(patches.length, !done) }),
        onError: fail(place),
      },
    );
  };

  const removeTask = (t: Tarefa, place: ToastPlace = 'canvas') => {
    const snapshot = subtree(tarefas, t.id);
    closePopover();
    setSelected(null);
    deleteTarefa.mutate(
      { id: t.id },
      { onSuccess: (r) => undo.show({ message: 'Tarefa excluída', place, undo: () => restoreTarefas.mutateAsync({ ids: r.ids, snapshot }) }), onError: fail(place) },
    );
  };

  const taskActions: TaskActions = {
    create: (input, origem, place) => createTask(input, origem, place),
    update: (id, patch) => updateTarefa.mutate({ id, patch }, { onError: fail('panel') }),
    toggle: (t, origem, place) => toggleTask(t, origem, place),
    remove: (t, place) => removeTask(t, place),
    sort: (id, ordem) => updateLista.mutate({ id, patch: { ordem } }, { onError: fail('panel') }),
    rename: (id, nome) => updateLista.mutate({ id, patch: { nome } }, { onError: fail('panel') }),
    createLista: (nome) => createLista.mutate({ nome }, { onError: fail() }),
    openShortcuts: () => setHelp(true),
    openEvent: (id) => {
      setCur({ mode: 'agenda' });
      setPopover({ kind: 'evento', id, anchor: null });
    },
  };

  const openItem = (it: GridItem, at: AnchorRect | null) => {
    if (it.kind === 'evento') setPopover({ kind: 'evento', id: it.id, anchor: at });
    else setPopover({ kind: 'tarefa', id: it.id, anchor: at });
  };
  const onToggleGrid = (it: GridItem) => it.tarefa && toggleTask(it.tarefa, 'circulo');
  const editTask = (t: Tarefa) => {
    setDraft(draftFromTarefa(t, defaults, ymd(now)));
    setPopover({ kind: 'quick', anchor: popover?.anchor ?? null });
  };
  const openEditorFor = (e: Evento) => {
    setPopover(null);
    setDraft(null);
    setEditor(draftFromEvento(e));
  };
  const newEditor = () => {
    const h = Math.min(23, now.getHours() + 1);
    setPopover(null);
    setDraft(null);
    setEditor(newDraft(cur.date, h * 60, Math.min(DAY_MINUTES, h * 60 + 60), false, defaults));
  };

  // ---- keyboard ----
  const keyState = React.useRef({ cur, selected, items, popover, editor, ask });
  keyState.current = { cur, selected, items, popover, editor, ask };
  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const s = keyState.current;
      if (s.editor || s.ask || document.querySelector('[role="dialog"][data-state="open"]')) return;
      const a = resolveShortcut(e);
      if (!a) return;
      const d = parseYmd(s.cur.date);
      const sel = s.selected ? s.items.find((i) => i.key === s.selected) : undefined;
      switch (a.type) {
        case 'help':
          setHelp(true);
          break;
        case 'prev':
        case 'next':
          setCur({ date: ymd(shiftPeriod(s.cur.view, d, a.type === 'next' ? 1 : -1)) });
          break;
        case 'today':
          setCur({ date: ymd(getNow()) });
          break;
        case 'goto':
          setGoto(true);
          break;
        case 'view':
          setCur({ view: a.view, mode: 'agenda' });
          break;
        case 'create-editor':
          newEditor();
          break;
        case 'quick-create': {
          const h = Math.min(23, getNow().getHours() + 1);
          setDraft(newDraft(s.cur.date, a.allDay ? 9 * 60 : h * 60, a.allDay ? 10 * 60 : Math.min(DAY_MINUTES, h * 60 + 60), a.allDay, defaults));
          setPopover({ kind: 'quick', anchor: null });
          break;
        }
        case 'edit':
          if (sel?.evento) openEditorFor(sel.evento);
          else if (sel?.tarefa) editTask(sel.tarefa);
          break;
        case 'delete':
          if (s.popover?.kind === 'quick') return;
          if (sel?.evento) removeEvento(sel.evento);
          else if (sel?.tarefa) removeTask(sel.tarefa);
          break;
        case 'undo':
          void undo.undoLast();
          break;
        case 'escape':
          if (s.popover) closePopover();
          else setSelected(null);
          return;
        case 'settings':
          onOpenSettings?.();
          break;
        default:
          return;
      }
      e.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [undo, getNow]);

  // ---- render ----
  const timeView = cur.view === 'dia' || cur.view === 'semana' || cur.view === '4dias';
  const days = timeView ? viewDays(cur.view as 'dia' | 'semana' | '4dias', anchor, toggles.fins) : [];
  const quickDraft = popover?.kind === 'quick' ? draft : null;
  const evPopover = popover?.kind === 'evento' ? eventos.find((e) => e.id === popover.id) : undefined;
  const tkPopover = popover?.kind === 'tarefa' ? tarefas.find((t) => t.id === popover.id) : undefined;
  const loadError = agendasQ.isError && !agendasQ.data ? agendasQ : eventosQ.isError && !eventosQ.data ? eventosQ : null;
  const ownAgendas = agendas.filter((a) => a.propria);
  const otherAgendas = agendas.filter((a) => !a.propria);

  const canvas = (() => {
    if (loadError) return <RetryableError error={loadError.error} onRetry={() => loadError.refetch()} title="Não foi possível carregar a agenda." />;
    if (agendasQ.showSkeleton) return <div className="h-full animate-pulse rounded-2xl bg-muted/40" data-testid="agenda-skeleton" aria-label="Carregando agenda" />;
    if (cur.mode === 'tarefas')
      return <TasksFullView listas={listas} tasks={tarefas} actions={taskActions} today={now} showCompleted={toggles.concluidas} eventRows={eventos.filter((e) => visible.has(e.agenda_id)).map((e) => eventAsTaskRow(e, agendas))} />;
    if (editor)
      return (
        <EventEditor
          key={editor.id ?? 'novo'}
          hooks={hooks}
          initial={editor}
          agendas={agendas}
          config={config}
          organizer={organizer}
          dayItems={items.filter((i) => i.day === editor.day)}
          renderContactAction={renderContactAction}
          onCancel={() => setEditor(null)}
          onSave={(d) => saveDraft(d, 'editor')}
          saving={createEvento.isPending || updateEvento.isPending}
        />
      );
    if (timeView)
      return (
        <TimeGrid
          days={days}
          items={items}
          now={now}
          draft={quickDraft}
          selectedKey={selected}
          dimPast={config.escurecer_passados}
          onCreate={startDraft}
          onOpen={openItem}
          onMove={(it, day, r) => moveOrResize(it, day, r, 'movido')}
          onResize={(it, r) => moveOrResize(it, it.day, r, 'redimensionado')}
          onToggleTask={onToggleGrid}
          onSelect={setSelected}
          onDayHeader={(d) => setCur({ view: 'dia', date: ymd(d) })}
          draftRef={draftRef}
        />
      );
    if (cur.view === 'mes')
      return <MonthView anchor={anchor} items={items} now={now} onOpen={openItem} onToggleTask={onToggleGrid} onCreateDay={(day, at) => startDraft(day, { start: 0, end: DAY_MINUTES }, true, at)} onShowDay={(d) => setCur({ view: 'dia', date: ymd(d) })} />;
    if (cur.view === 'programacao') return <ScheduleView from={startOfDay(anchor)} items={items} now={now} onOpen={openItem} onToggleTask={onToggleGrid} />;
    return <YearView year={anchor.getFullYear()} now={now} onPickDay={(d) => setCur({ view: 'dia', date: ymd(d) })} />;
  })();

  return (
    <div className="flex h-full min-h-0 flex-col bg-muted/30 text-foreground" data-testid="agenda-app">
      {/* Top bar */}
      <header className="flex h-16 shrink-0 items-center gap-2 px-3">
        <IconButton label={rail ? 'Recolher menu' : 'Expandir menu'} pressed={rail} onClick={() => setRail((r) => !r)}>
          <Menu className="h-5 w-5" />
        </IconButton>
        <span className="mr-4 hidden items-center gap-2 text-xl sm:flex">
          <CalendarDays className="h-6 w-6 text-primary" aria-hidden /> {title}
        </span>
        <button type="button" onClick={() => setCur({ date: ymd(getNow()) })} className="h-9 rounded-full border border-border px-4 text-sm font-medium hover:bg-accent">
          Hoje
        </button>
        <IconButton label="Período anterior" onClick={() => setCur({ date: ymd(shiftPeriod(cur.view, anchor, -1)) })}>
          <ChevronLeft className="h-5 w-5" />
        </IconButton>
        <IconButton label="Próximo período" onClick={() => setCur({ date: ymd(shiftPeriod(cur.view, anchor, 1)) })}>
          <ChevronRight className="h-5 w-5" />
        </IconButton>
        <h1 className="truncate text-[22px]" aria-live="polite" data-testid="agenda-period-title">
          {cur.mode === 'tarefas' ? 'Tarefas' : periodTitle(cur.view, anchor, toggles.fins)}
        </h1>
        {cur.mode === 'agenda' && timeView && <span className="rounded-md bg-muted px-1.5 py-0.5 text-xs text-muted-foreground">Semana {isoWeek(anchor)}</span>}
        {(eventosQ.isRefreshing || tarefasQ.isRefreshing) && <span className="h-2 w-2 animate-pulse rounded-full bg-primary" aria-label="Atualizando" />}
        <span className="flex-1" />
        <IconButton label="Atalhos do teclado" onClick={() => setHelp(true)}>
          <HelpCircle className="h-5 w-5" />
        </IconButton>
        <div className="relative">
          <button type="button" aria-haspopup="menu" aria-expanded={viewMenu} onClick={() => setViewMenu((o) => !o)} className="flex h-9 items-center gap-1 rounded-full border border-border px-4 text-sm font-medium hover:bg-accent" data-testid="agenda-view-switcher">
            {VIEW_OPTIONS.find((v) => v.view === cur.view)?.label} <ChevronDown className="h-4 w-4" />
          </button>
          {viewMenu && (
            <ViewMenu
              view={cur.view}
              toggles={toggles}
              onView={(v) => {
                setViewMenu(false);
                setCur({ view: v, mode: 'agenda' });
              }}
              onToggle={(k) => setToggles((t) => ({ ...t, [k]: !t[k] }))}
              onClose={() => setViewMenu(false)}
            />
          )}
        </div>
        <PillTabs
          label="Agenda ou Tarefas"
          value={cur.mode}
          onChange={(mode) => setCur({ mode })}
          options={[
            { value: 'agenda', label: 'Agenda' },
            { value: 'tarefas', label: 'Tarefas' },
          ]}
        />
      </header>
      <div className="flex min-h-0 flex-1">
        {/* Left rail */}
        {rail && (
          <nav className="w-64 shrink-0 space-y-4 overflow-y-auto px-2 pb-4" aria-label="Agendas">
            <div className="relative px-1">
              <div className="inline-flex overflow-hidden rounded-2xl bg-card shadow-md">
                <button type="button" onClick={newEditor} className="flex h-14 items-center gap-3 pl-4 pr-3 text-sm font-medium hover:bg-accent" data-testid="agenda-criar">
                  <Plus className="h-6 w-6 text-primary" /> Criar
                </button>
                <button type="button" aria-label="Mais opções de criação" aria-haspopup="menu" aria-expanded={createMenu} onClick={() => setCreateMenu((o) => !o)} className="h-14 px-2 hover:bg-accent">
                  <ChevronDown className="h-4 w-4" />
                </button>
              </div>
              {createMenu && (
                <ul role="menu" className="absolute left-1 top-16 z-30 w-48 rounded-md border border-border bg-popover py-1 text-sm shadow-lg">
                  <li>
                    <button type="button" role="menuitem" className="w-full px-4 py-2 text-left hover:bg-accent" onClick={() => { setCreateMenu(false); newEditor(); }}>
                      Evento
                    </button>
                  </li>
                  <li>
                    <button
                      type="button"
                      role="menuitem"
                      className="w-full px-4 py-2 text-left hover:bg-accent"
                      onClick={() => {
                        setCreateMenu(false);
                        const h = Math.min(23, now.getHours() + 1);
                        setDraft(newDraft(cur.date, h * 60, h * 60 + 30, false, defaults, 'tarefa'));
                        setPopover({ kind: 'quick', anchor: null });
                      }}
                    >
                      Tarefa
                    </button>
                  </li>
                </ul>
              )}
            </div>
            <MiniMonth anchor={anchor} now={now} range={range} onPick={(d) => setCur({ date: ymd(d), mode: 'agenda' })} />
            <CalendarList title="Minhas agendas" agendas={ownAgendas} onToggle={(a) => updateAgenda.mutate({ id: a.id, patch: { visivel: !a.visivel } }, { onError: fail() })} />
            {otherAgendas.length > 0 && <CalendarList title="Outras agendas" agendas={otherAgendas} onToggle={(a) => updateAgenda.mutate({ id: a.id, patch: { visivel: !a.visivel } }, { onError: fail() })} />}
          </nav>
        )}
        {/* Main canvas */}
        <main className="relative min-w-0 flex-1 overflow-hidden rounded-2xl bg-card shadow-xs" aria-label={title}>
          {canvas}
          <Snackbar controller={undo} place="canvas" />
        </main>
        {panel && cur.mode === 'agenda' && (
          <TasksPanel listas={listas} tasks={tarefas} actions={taskActions} today={now} showCompleted={toggles.concluidas} onClose={() => setPanel(false)} onOpenFull={() => { setPanel(false); setCur({ mode: 'tarefas' }); }}>
            <Snackbar controller={undo} place="panel" />
          </TasksPanel>
        )}
        {/* Right icon strip */}
        <div className="flex w-14 shrink-0 flex-col items-center gap-2 pt-2" aria-label="Painéis laterais" role="toolbar">
          <IconButton label="Tarefas" pressed={panel} onClick={() => setPanel((p) => !p)} testId="agenda-tasks-launcher">
            <CheckSquare className="h-5 w-5" />
          </IconButton>
          <IconButton label="Abrir Tarefas em tela cheia" onClick={() => setCur({ mode: 'tarefas' })}>
            <ListTodo className="h-5 w-5" />
          </IconButton>
        </div>
      </div>

      {quickDraft && (
        <QuickCreate
          hooks={hooks}
          draft={quickDraft}
          onChange={setDraft}
          onSave={() => saveDraft(quickDraft)}
          onMore={() => {
            setEditor(quickDraft);
            setPopover(null);
            setDraft(null);
          }}
          onClose={closePopover}
          anchor={popover?.anchor ?? null}
          agendas={agendas}
          listas={listas}
          config={config}
          organizer={organizer}
          renderContactAction={renderContactAction}
          ignoreOutside={(t) => !!draftRef.current?.contains(t)}
        />
      )}
      {evPopover && (
        <EventDetailPopover
          evento={evPopover}
          agendas={agendas}
          anchor={popover?.anchor ?? null}
          meEmail={organizer?.email}
          onClose={closePopover}
          onEdit={() => openEditorFor(evPopover)}
          onDelete={() => removeEvento(evPopover)}
          onDuplicate={() => {
            closePopover();
            createEvento.mutate({ input: eventoToInput(evPopover), envio: 'nao_enviar' }, { onSuccess: (s) => undo.show({ message: 'Evento salvo', undo: () => deleteEvento.mutateAsync({ id: s.id, envio: 'nao_enviar' }) }), onError: fail() });
          }}
          onCopyTo={(agendaId) => {
            closePopover();
            createEvento.mutate({ input: { ...eventoToInput(evPopover), agenda_id: agendaId }, envio: 'nao_enviar' }, { onSuccess: (s) => undo.show({ message: 'Evento salvo', undo: () => deleteEvento.mutateAsync({ id: s.id, envio: 'nao_enviar' }) }), onError: fail() });
          }}
          onRsvp={(r) =>
            updateEvento.mutate(
              { id: evPopover.id, patch: { convidados: evPopover.convidados.map((g) => (g.email.toLowerCase() === organizer?.email.toLowerCase() ? { ...g, resposta: r } : g)) }, before: evPopover, acao: 'editado', envio: 'nao_enviar' },
              { onError: fail() },
            )
          }
          renderContactAction={renderContactAction}
        />
      )}
      {tkPopover && (
        <TaskDetailPopover
          tarefa={tkPopover}
          listas={listas}
          tasksAgenda={tasksAgenda}
          anchor={popover?.anchor ?? null}
          onClose={closePopover}
          onEdit={() => editTask(tkPopover)}
          onDelete={() => removeTask(tkPopover)}
          onToggle={() => toggleTask(tkPopover, 'popover')}
          onOpenList={() => {
            closePopover();
            setPanel(true);
          }}
        />
      )}
      <GuestNotifyDialog
        kind={ask?.kind ?? null}
        onAnswer={(a) => {
          const pending = ask;
          setAsk(null);
          if (pending && a !== 'voltar') pending.run(a);
        }}
      />
      <ShortcutsDialog open={help} onOpenChange={setHelp} />
      <GotoDialog
        open={goto}
        initial={cur.date}
        onClose={() => setGoto(false)}
        onGo={(d) => {
          setGoto(false);
          setCur({ date: d, mode: 'agenda' });
        }}
      />
    </div>
  );
}

function ViewMenu({ view, toggles, onView, onToggle, onClose }: { view: AgendaView; toggles: Record<'fins' | 'recusados' | 'concluidas' | 'tarefas', boolean>; onView: (v: AgendaView) => void; onToggle: (k: 'fins' | 'recusados' | 'concluidas' | 'tarefas') => void; onClose: () => void }) {
  const ref = React.useRef<HTMLUListElement>(null);
  React.useEffect(() => {
    ref.current?.querySelector<HTMLElement>('[aria-checked="true"]')?.focus();
    const out = (e: PointerEvent) => !ref.current?.parentElement?.contains(e.target as Node) && onClose();
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    document.addEventListener('pointerdown', out);
    document.addEventListener('keydown', esc);
    return () => {
      document.removeEventListener('pointerdown', out);
      document.removeEventListener('keydown', esc);
    };
  }, [onClose]);
  const toggleRow = (k: 'fins' | 'recusados' | 'concluidas' | 'tarefas', label: string) => (
    <li>
      <button type="button" role="menuitemcheckbox" aria-checked={toggles[k]} onClick={() => onToggle(k)} className="flex w-full items-center gap-3 px-4 py-2 text-left hover:bg-accent">
        <span className="w-4">{toggles[k] ? '✓' : ''}</span>
        {label}
      </button>
    </li>
  );
  return (
    <ul ref={ref} role="menu" className="absolute right-0 top-11 z-40 w-64 rounded-md border border-border bg-popover py-1 text-sm shadow-lg" data-testid="agenda-view-menu">
      {VIEW_OPTIONS.map((o) => (
        <li key={o.view}>
          <button type="button" role="menuitemradio" aria-checked={o.view === view} onClick={() => onView(o.view)} className={cn('flex w-full items-center justify-between px-4 py-2 text-left hover:bg-accent', o.view === view && 'bg-accent/60')}>
            {o.label}
            <kbd className="text-xs text-muted-foreground">{o.key}</kbd>
          </button>
        </li>
      ))}
      <li role="separator" className="my-1 border-t border-border" />
      {toggleRow('fins', 'Mostrar fins de semana')}
      {toggleRow('recusados', 'Mostrar eventos recusados')}
      {toggleRow('tarefas', 'Mostrar tarefas')}
      {toggleRow('concluidas', 'Mostrar tarefas concluídas')}
    </ul>
  );
}

function CalendarList({ title, agendas, onToggle }: { title: string; agendas: { id: string; nome: string; cor: string; visivel: boolean }[]; onToggle: (a: { id: string; visivel: boolean }) => void }) {
  const [open, setOpen] = React.useState(true);
  return (
    <section className="px-1">
      <button type="button" aria-expanded={open} onClick={() => setOpen((o) => !o)} className="flex w-full items-center justify-between rounded-md px-2 py-1.5 text-sm font-medium hover:bg-accent">
        {title}
        <ChevronDown className={cn('h-4 w-4 transition-transform', !open && '-rotate-90')} />
      </button>
      {open && (
        <ul>
          {agendas.map((a) => (
            <li key={a.id}>
              <label className="flex cursor-pointer items-center gap-3 rounded-md px-2 py-1.5 text-sm hover:bg-accent">
                <input type="checkbox" className="h-4 w-4" style={{ accentColor: a.cor }} checked={a.visivel} onChange={() => onToggle(a)} data-testid={`agenda-cal-${a.id}`} />
                <span className="truncate">{a.nome}</span>
              </label>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function GotoDialog({ open, initial, onClose, onGo }: { open: boolean; initial: string; onClose: () => void; onGo: (d: string) => void }) {
  const [v, setV] = React.useState(initial);
  React.useEffect(() => {
    if (open) setV(initial);
  }, [open, initial]);
  return (
    <Modal
      open={open}
      onOpenChange={(o) => !o && onClose()}
      title="Ir para a data"
      footer={
        <>
          <TextButton onClick={onClose}>Cancelar</TextButton>
          <TextButton primary onClick={() => v && onGo(v)}>
            Ir
          </TextButton>
        </>
      }
    >
      <input type="date" aria-label="Data" value={v} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && v && onGo(v)} className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm" />
    </Modal>
  );
}
