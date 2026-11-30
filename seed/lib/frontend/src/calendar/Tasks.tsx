/**
 * Calendar organ -- Tarefas: the side panel (spec §9.2) and the full view (spec §9.3).
 *
 * Inline add at the top (Título, Detalhes, Hoje / Amanhã / date-time chips) that AUTOSAVES (no Save button) once it
 * has a title; subtasks indented 32 px (Enter opens the next sibling, Esc cancels an empty one); completion in place
 * with the row collapsing into "Concluídas (n)" after ~0.7 s; star; per-list sort (persisted on the list); row and
 * list kebab menus. An event can appear as a read-only task row (full view, "Eventos da agenda").
 */
import { CalendarDays, CheckCircle2, ChevronDown, Circle, Clock, ExternalLink, GripVertical, MoreVertical, Plus, Star, Target, Trash2, X } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import { groupByDay, ORDEM_LABEL, sortTasks, taskWhenLabel, type EventTaskRow } from './items';
import { addDays, parseYmd, shortDate, ymd } from './time';
import type { ListaTarefas, OrigemTarefa, Tarefa, TarefaInput, TarefasOrdem } from './types';
import { IconButton } from './ui';
import type { ToastPlace } from './undo';

export interface TaskActions {
  create: (input: TarefaInput, origem: OrigemTarefa, place: ToastPlace) => Promise<Tarefa | void> | void;
  update: (id: string, patch: Partial<TarefaInput>) => void;
  toggle: (t: Tarefa, origem: OrigemTarefa, place: ToastPlace) => void;
  remove: (t: Tarefa, place: ToastPlace) => void;
  sort: (listaId: string, ordem: TarefasOrdem) => void;
  rename: (listaId: string, nome: string) => void;
  createLista: (nome: string) => void;
  openShortcuts: () => void;
  openEvent?: (eventoId: string) => void;
}

/** How long a just-completed row stays struck in the active list before collapsing into Concluídas. */
export const COLLAPSE_DELAY_MS = 700;

const fld = 'rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring';

function Chip({ children, onClick, active, label }: { children: React.ReactNode; onClick?: () => void; active?: boolean; label?: string }) {
  return (
    <button type="button" aria-label={label} aria-pressed={active} onClick={onClick} className={cn('inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs', active ? 'border-primary bg-primary/10 text-foreground' : 'border-border text-muted-foreground hover:bg-accent')}>
      {children}
    </button>
  );
}

function Kebab({ label, items }: { label: string; items: ({ label: string; onSelect: () => void; disabled?: boolean; reason?: string; checked?: boolean } | 'sep' | { heading: string })[] }) {
  const [open, setOpen] = React.useState(false);
  const ref = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    if (!open) return;
    const close = (e: PointerEvent) => !ref.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('pointerdown', close);
    document.addEventListener('keydown', esc);
    return () => {
      document.removeEventListener('pointerdown', close);
      document.removeEventListener('keydown', esc);
    };
  }, [open]);
  return (
    <div ref={ref} className="relative">
      <IconButton label={label} onClick={() => setOpen((o) => !o)} className="h-8 w-8">
        <MoreVertical className="h-4 w-4" />
      </IconButton>
      {open && (
        <ul role="menu" className="absolute right-0 top-9 z-30 min-w-60 rounded-md border border-border bg-popover py-1 text-sm shadow-lg">
          {items.map((it, i) =>
            it === 'sep' ? (
              <li key={i} role="separator" className="my-1 border-t border-border" />
            ) : 'heading' in it ? (
              <li key={i} className="px-4 pb-1 pt-2 text-xs font-medium text-muted-foreground">
                {it.heading}
              </li>
            ) : (
              <li key={i}>
                <button
                  type="button"
                  role={it.checked === undefined ? 'menuitem' : 'menuitemradio'}
                  aria-checked={it.checked}
                  disabled={it.disabled}
                  title={it.disabled ? it.reason : undefined}
                  className="flex w-full items-center gap-2 px-4 py-2 text-left hover:bg-accent disabled:cursor-not-allowed disabled:opacity-50"
                  onClick={() => {
                    setOpen(false);
                    it.onSelect();
                  }}
                >
                  <span className="w-4">{it.checked ? '✓' : ''}</span>
                  <span className="flex-1">{it.label}</span>
                </button>
                {it.disabled && it.reason && <span className="block px-10 pb-1 text-xs text-muted-foreground">{it.reason}</span>}
              </li>
            ),
          )}
        </ul>
      )}
    </div>
  );
}

// ---- inline add ----------------------------------------------------------------------------------

function InlineAdd({ listaId, parentId, today, onCommit, onCancel, indent, autoNext }: { listaId: string; parentId: string | null; today: Date; onCommit: (input: TarefaInput) => void; onCancel: () => void; indent?: boolean; autoNext?: boolean }) {
  const [titulo, setTitulo] = React.useState('');
  const [detalhes, setDetalhes] = React.useState('');
  const [data, setData] = React.useState<string | null>(null);
  const [hora, setHora] = React.useState<string | null>(null);
  const [picker, setPicker] = React.useState(false);
  const ref = React.useRef<HTMLDivElement>(null);
  const titleRef = React.useRef<HTMLInputElement>(null);
  const state = React.useRef({ titulo, detalhes, data, hora });
  state.current = { titulo, detalhes, data, hora };
  const t = ymd(today);
  const amanha = ymd(addDays(today, 1));

  const commit = (keepOpen: boolean) => {
    const s = state.current;
    if (!s.titulo.trim()) {
      if (!keepOpen) onCancel();
      return;
    }
    onCommit({ lista_id: listaId, parent_id: parentId, titulo: s.titulo.trim(), detalhes: s.detalhes.trim() || null, data: s.data, hora: s.data ? s.hora : null, prazo: null, estrela: false, posicao: -Date.now(), recorrencia: null });
    setTitulo('');
    setDetalhes('');
    if (!keepOpen) onCancel();
    else titleRef.current?.focus();
  };

  // Autosave when focus leaves the row.
  const onBlur = (e: React.FocusEvent) => {
    if (ref.current?.contains(e.relatedTarget as Node)) return;
    commit(false);
  };

  return (
    <div ref={ref} onBlur={onBlur} className={cn('flex gap-2 rounded-md bg-accent/40 px-2 py-2', indent && 'ml-8')} data-testid="agenda-task-inline-add">
      <Circle className="mt-1 h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
      <div className="min-w-0 flex-1 space-y-1">
        <input
          ref={titleRef}
          autoFocus
          aria-label="Título"
          placeholder="Título"
          value={titulo}
          onChange={(e) => setTitulo(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              commit(!!autoNext);
            } else if (e.key === 'Escape') {
              e.stopPropagation();
              if (!titulo.trim()) onCancel();
              else commit(false);
            }
          }}
          className="w-full bg-transparent text-sm outline-hidden"
        />
        {!parentId && <input aria-label="Detalhes" placeholder="Detalhes" value={detalhes} onChange={(e) => setDetalhes(e.target.value)} className="w-full bg-transparent text-xs text-muted-foreground outline-hidden" />}
        <div className="flex flex-wrap gap-1.5">
          <Chip active={data === t} onClick={() => setData(data === t ? null : t)}>
            Hoje
          </Chip>
          <Chip active={data === amanha} onClick={() => setData(data === amanha ? null : amanha)}>
            Amanhã
          </Chip>
          <Chip label="Escolher data e hora" active={!!data && data !== t && data !== amanha} onClick={() => setPicker((p) => !p)}>
            <Clock className="h-3.5 w-3.5" />
            {data && data !== t && data !== amanha ? shortDate(parseYmd(data)) : null}
            {hora ? ` ${hora}` : null}
          </Chip>
        </div>
        {picker && (
          <div className="flex flex-wrap gap-2 pt-1">
            <input type="date" aria-label="Data" className={cn(fld, 'h-8')} value={data ?? ''} onChange={(e) => setData(e.target.value || null)} />
            <input type="time" step={900} aria-label="Hora" className={cn(fld, 'h-8')} value={hora ?? ''} onChange={(e) => setHora(e.target.value || null)} />
          </div>
        )}
      </div>
    </div>
  );
}

// ---- rows ----------------------------------------------------------------------------------------

interface RowProps {
  t: Tarefa;
  indent: boolean;
  underDayHeader: boolean;
  listas: ListaTarefas[];
  actions: TaskActions;
  place: ToastPlace;
  struck: boolean;
  onAddSubtask: (t: Tarefa) => void;
}

function TaskRow({ t, indent, underDayHeader, listas, actions, place, struck, onAddSubtask }: RowProps) {
  const [editing, setEditing] = React.useState(false);
  const [titulo, setTitulo] = React.useState(t.titulo);
  const [prazoOpen, setPrazoOpen] = React.useState(false);
  React.useEffect(() => setTitulo(t.titulo), [t.titulo]);
  const done = t.concluida;
  const when = taskWhenLabel(t, underDayHeader);
  const others = listas.filter((l) => l.id !== t.lista_id);
  return (
    <li className={cn('group flex items-start gap-2 rounded-md px-1 py-1.5 hover:bg-accent/50 focus-within:bg-accent/50', indent && 'ml-8')} data-testid={`agenda-task-row-${t.id}`}>
      <GripVertical className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground opacity-0 group-hover:opacity-100 group-focus-within:opacity-100" aria-hidden />
      <button
        type="button"
        aria-label={done || struck ? `Marcar "${t.titulo}" como não concluída` : `Marcar "${t.titulo}" como concluída`}
        onClick={() => actions.toggle(t, 'painel', place)}
        className="group/c mt-0.5 shrink-0 rounded-full text-primary focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
      >
        {done || struck ? (
          <CheckCircle2 className="h-4 w-4" />
        ) : (
          <>
            <Circle className="h-4 w-4 group-hover/c:hidden" />
            <CheckCircle2 className="hidden h-4 w-4 group-hover/c:block" />
          </>
        )}
      </button>
      <div className="min-w-0 flex-1">
        {editing && !done ? (
          <input
            autoFocus
            aria-label="Título da tarefa"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            onBlur={() => {
              setEditing(false);
              if (titulo.trim() && titulo !== t.titulo) actions.update(t.id, { titulo: titulo.trim() });
              else setTitulo(t.titulo);
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') (e.target as HTMLInputElement).blur();
              if (e.key === 'Escape') {
                e.stopPropagation();
                setTitulo(t.titulo);
                setEditing(false);
              }
            }}
            className="w-full bg-transparent text-sm outline-hidden"
          />
        ) : (
          <button type="button" onClick={() => setEditing(true)} disabled={done} className={cn('block w-full truncate text-left text-sm', (done || struck) && 'text-muted-foreground line-through')}>
            {t.titulo || '(Sem título)'}
          </button>
        )}
        {t.detalhes && !done && <p className="truncate text-xs text-muted-foreground">{t.detalhes}</p>}
        {done && t.concluida_em ? (
          <p className="text-xs text-muted-foreground">Concluída em: {shortDate(new Date(t.concluida_em))}</p>
        ) : (
          <div className="mt-0.5 flex flex-wrap gap-1">
            {when && (
              <span className="inline-flex items-center gap-1 rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" aria-hidden /> {when}
              </span>
            )}
            {t.prazo && (
              <span className="inline-flex items-center gap-1 rounded-full border border-border px-2 py-0.5 text-xs text-muted-foreground">
                <Target className="h-3 w-3" aria-hidden /> Data de conclusão: {shortDate(parseYmd(t.prazo))}
              </span>
            )}
          </div>
        )}
        {prazoOpen && (
          <input
            type="date"
            autoFocus
            aria-label="Prazo"
            className={cn(fld, 'mt-1 h-8')}
            defaultValue={t.prazo ?? ymd(addDays(t.data ? parseYmd(t.data) : new Date(), 1))}
            onBlur={(e) => {
              setPrazoOpen(false);
              if (e.target.value) actions.update(t.id, { prazo: e.target.value });
            }}
          />
        )}
      </div>
      {done ? (
        <IconButton label={`Excluir "${t.titulo}"`} onClick={() => actions.remove(t, place)} className="h-8 w-8 opacity-0 group-hover:opacity-100 group-focus-within:opacity-100">
          <Trash2 className="h-4 w-4" />
        </IconButton>
      ) : (
        <>
          <Kebab
            label={`Opções de "${t.titulo}"`}
            items={[
              { label: t.prazo ? 'Alterar prazo' : 'Adicionar prazo', onSelect: () => setPrazoOpen(true) },
              ...(t.parent_id ? [] : [{ label: 'Adicionar uma subtarefa', onSelect: () => onAddSubtask(t) }]),
              { label: 'Excluir', onSelect: () => actions.remove(t, place) },
              'sep' as const,
              { heading: 'Listas' },
              ...listas.filter((l) => l.id === t.lista_id).map((l) => ({ label: l.nome, onSelect: () => undefined, checked: true })),
              ...others.map((l) => ({ label: l.nome, onSelect: () => actions.update(t.id, { lista_id: l.id }), checked: false })),
            ]}
          />
          <IconButton
            label={t.estrela ? `Remover estrela de "${t.titulo}"` : `Marcar "${t.titulo}" com estrela`}
            pressed={t.estrela}
            onClick={() => actions.update(t.id, { estrela: !t.estrela, estrela_em: !t.estrela ? new Date().toISOString() : null })}
            className={cn('h-8 w-8', !t.estrela && 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100')}
          >
            <Star className={cn('h-4 w-4', t.estrela && 'fill-primary text-primary')} />
          </IconButton>
        </>
      )}
    </li>
  );
}

/** Tracks rows completed a moment ago (they stay struck in place before collapsing). */
function useRecentlyDone(tasks: Tarefa[]) {
  const [recent, setRecent] = React.useState<Set<string>>(new Set());
  const prev = React.useRef(new Map(tasks.map((t) => [t.id, t.concluida])));
  React.useEffect(() => {
    const newly = tasks.filter((t) => t.concluida && prev.current.get(t.id) === false).map((t) => t.id);
    prev.current = new Map(tasks.map((t) => [t.id, t.concluida]));
    if (!newly.length) return;
    setRecent((s) => new Set([...s, ...newly]));
    const h = setTimeout(() => setRecent((s) => new Set([...s].filter((id) => !newly.includes(id)))), COLLAPSE_DELAY_MS);
    return () => clearTimeout(h);
  }, [tasks]);
  return recent;
}

export interface TaskListCardProps {
  lista: ListaTarefas;
  tasks: Tarefa[];
  listas: ListaTarefas[];
  actions: TaskActions;
  today: Date;
  place: ToastPlace;
  showCompleted: boolean;
  /** Read-only rows for events (full view). */
  bare?: boolean;
}

export function TaskListCard({ lista, tasks, listas, actions, today, place, showCompleted, bare }: TaskListCardProps) {
  const [adding, setAdding] = React.useState(false);
  const [subFor, setSubFor] = React.useState<string | null>(null);
  const [doneOpen, setDoneOpen] = React.useState(false);
  const [renaming, setRenaming] = React.useState(false);
  const recent = useRecentlyDone(tasks);
  const mine = tasks.filter((t) => t.lista_id === lista.id);
  const open = mine.filter((t) => !t.concluida || recent.has(t.id));
  const done = mine.filter((t) => t.concluida && !recent.has(t.id)).sort((a, b) => (b.concluida_em ?? '').localeCompare(a.concluida_em ?? ''));
  const tops = sortTasks(open.filter((t) => !t.parent_id || !open.some((p) => p.id === t.parent_id)), lista.ordem);
  const childrenOf = (id: string) => sortTasks(open.filter((t) => t.parent_id === id), 'minha');
  const old = mine.filter((t) => !t.concluida && t.data && t.data < ymd(today));

  const rowsFor = (list: Tarefa[], underHeader: boolean) =>
    list.flatMap((t) => [
      <TaskRow key={t.id} t={t} indent={false} underDayHeader={underHeader} listas={listas} actions={actions} place={place} struck={recent.has(t.id)} onAddSubtask={(p) => setSubFor(p.id)} />,
      ...childrenOf(t.id).map((c) => <TaskRow key={c.id} t={c} indent underDayHeader={underHeader} listas={listas} actions={actions} place={place} struck={recent.has(c.id)} onAddSubtask={() => undefined} />),
      ...(subFor === t.id
        ? [
            <li key={`sub-${t.id}`}>
              <InlineAdd listaId={lista.id} parentId={t.id} today={today} indent autoNext onCommit={(input) => void actions.create(input, 'painel', place)} onCancel={() => setSubFor(null)} />
            </li>,
          ]
        : []),
    ]);

  return (
    <section className={cn('flex min-h-0 flex-col', !bare && 'rounded-2xl border border-border bg-card p-3')} aria-label={lista.nome} data-testid={`agenda-task-list-${lista.id}`}>
      <div className="flex items-center gap-2">
        {renaming ? (
          <input
            autoFocus
            aria-label="Nome da lista"
            defaultValue={lista.nome}
            className={cn(fld, 'h-8 flex-1')}
            onBlur={(e) => {
              setRenaming(false);
              if (e.target.value.trim() && e.target.value !== lista.nome) actions.rename(lista.id, e.target.value.trim());
            }}
            onKeyDown={(e) => e.key === 'Enter' && (e.target as HTMLInputElement).blur()}
          />
        ) : (
          !bare && <h3 className="flex-1 truncate text-base font-medium">{lista.nome}</h3>
        )}
        {bare && !renaming && <span className="flex-1" />}
        <Kebab
          label={`Opções da lista ${lista.nome}`}
          items={[
            { heading: 'Ordenar por' },
            ...(Object.keys(ORDEM_LABEL) as TarefasOrdem[]).map((o) => ({ label: ORDEM_LABEL[o], onSelect: () => actions.sort(lista.id, o), checked: lista.ordem === o })),
            'sep' as const,
            { label: 'Renomear lista', onSelect: () => setRenaming(true) },
            ...(lista.padrao ? [{ label: 'Excluir lista', onSelect: () => undefined, disabled: true, reason: 'A lista padrão não pode ser excluída.' }] : []),
            { label: 'Imprimir lista', onSelect: () => window.print() },
            { label: 'Excluir todas as tarefas concluídas', onSelect: () => done.filter((t) => !t.parent_id || !done.some((p) => p.id === t.parent_id)).forEach((t) => actions.remove(t, place)), disabled: done.length === 0, reason: done.length ? undefined : 'Nenhuma tarefa concluída.' },
            { label: 'Marcar tarefas antigas como concluídas', onSelect: () => old.forEach((t) => actions.toggle(t, 'painel', place)), disabled: old.length === 0, reason: old.length ? undefined : 'Nenhuma tarefa atrasada.' },
            { label: 'Atalhos do teclado', onSelect: actions.openShortcuts },
          ]}
        />
      </div>
      <button type="button" onClick={() => setAdding(true)} className="mt-1 flex items-center gap-3 rounded-md px-1 py-2 text-sm font-medium text-primary hover:bg-primary/10" data-testid="agenda-task-add">
        <Plus className="h-5 w-5" /> Adicionar uma tarefa
      </button>
      <div className="min-h-0 flex-1 overflow-y-auto">
        {adding && <InlineAdd listaId={lista.id} parentId={null} today={today} autoNext onCommit={(input) => void actions.create(input, 'painel', place)} onCancel={() => setAdding(false)} />}
        {open.length === 0 && !adding && <p className="px-2 py-6 text-center text-sm text-muted-foreground">Nenhuma tarefa aberta. Use “Adicionar uma tarefa” para criar a primeira.</p>}
        {lista.ordem === 'data' ? (
          groupByDay(tops, today).map((g) => (
            <div key={g.key}>
              <h4 className={cn('px-2 pt-3 text-xs font-medium', g.key === 'atrasadas' ? 'text-destructive' : 'text-muted-foreground')}>{g.label}</h4>
              <ul>{rowsFor(g.items, g.key !== 'sem-data' && g.key !== 'atrasadas')}</ul>
            </div>
          ))
        ) : (
          <ul>{rowsFor(tops, false)}</ul>
        )}
        {showCompleted && done.length > 0 && (
          <div className="mt-2 border-t border-border pt-1">
            <button type="button" aria-expanded={doneOpen} onClick={() => setDoneOpen((o) => !o)} className="flex w-full items-center gap-2 rounded-md px-1 py-2 text-sm font-medium hover:bg-accent">
              <ChevronDown className={cn('h-4 w-4 transition-transform', !doneOpen && '-rotate-90')} /> Concluídas ({done.length})
            </button>
            {doneOpen && <ul>{done.map((t) => <TaskRow key={t.id} t={t} indent={false} underDayHeader={false} listas={listas} actions={actions} place={place} struck={false} onAddSubtask={() => undefined} />)}</ul>}
          </div>
        )}
      </div>
    </section>
  );
}

// ---- side panel ----------------------------------------------------------------------------------

export function TasksPanel({ listas, tasks, actions, today, showCompleted, onClose, onOpenFull, children }: { listas: ListaTarefas[]; tasks: Tarefa[]; actions: TaskActions; today: Date; showCompleted: boolean; onClose: () => void; onOpenFull: () => void; children?: React.ReactNode }) {
  const [listaId, setListaId] = React.useState(() => listas.find((l) => l.padrao)?.id ?? listas[0]?.id);
  const lista = listas.find((l) => l.id === listaId) ?? listas[0];
  return (
    <aside className="relative flex w-[300px] shrink-0 flex-col border-l border-border bg-card" aria-label="Tarefas" data-testid="agenda-tasks-panel">
      <div className="flex items-start gap-1 px-3 pt-3">
        <div className="min-w-0 flex-1">
          <span className="block text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">Tarefas</span>
          <select aria-label="Lista" value={lista?.id} onChange={(e) => setListaId(e.target.value)} className="max-w-full rounded bg-transparent text-base font-medium hover:bg-accent">
            {listas.map((l) => (
              <option key={l.id} value={l.id}>
                {l.nome}
              </option>
            ))}
          </select>
        </div>
        <IconButton label="Abrir em Tarefas (tela cheia)" onClick={onOpenFull}>
          <ExternalLink className="h-4 w-4" />
        </IconButton>
        <IconButton label="Fechar Tarefas" onClick={onClose}>
          <X className="h-4 w-4" />
        </IconButton>
      </div>
      <div className="flex min-h-0 flex-1 flex-col px-2 pb-16">{lista ? <TaskListCard lista={lista} tasks={tasks} listas={listas} actions={actions} today={today} place="panel" showCompleted={showCompleted} bare /> : null}</div>
      {children}
    </aside>
  );
}

// ---- full view -----------------------------------------------------------------------------------

export function TasksFullView({ listas, tasks, actions, today, showCompleted, eventRows }: { listas: ListaTarefas[]; tasks: Tarefa[]; actions: TaskActions; today: Date; showCompleted: boolean; eventRows: EventTaskRow[] }) {
  const [filter, setFilter] = React.useState<'todas' | 'estrela'>('todas');
  const [hidden, setHidden] = React.useState<Set<string>>(new Set());
  const [newList, setNewList] = React.useState<string | null>(null);
  const [showEvents, setShowEvents] = React.useState(true);
  const starred = sortTasks(tasks.filter((t) => t.estrela && !t.concluida), 'estrela');
  return (
    <div className="flex h-full min-h-0" data-testid="agenda-tasks-full">
      <nav className="w-64 shrink-0 space-y-1 overflow-y-auto border-r border-border p-3" aria-label="Tarefas">
        <button type="button" aria-current={filter === 'todas'} onClick={() => setFilter('todas')} className={cn('flex w-full items-center gap-3 rounded-full px-4 py-2 text-sm', filter === 'todas' ? 'bg-primary/15 font-medium' : 'hover:bg-accent')}>
          <CheckCircle2 className="h-4 w-4" /> Todas as tarefas
        </button>
        <button type="button" aria-current={filter === 'estrela'} onClick={() => setFilter('estrela')} className={cn('flex w-full items-center gap-3 rounded-full px-4 py-2 text-sm', filter === 'estrela' ? 'bg-primary/15 font-medium' : 'hover:bg-accent')}>
          <Star className="h-4 w-4" /> Com estrela
        </button>
        <h3 className="px-4 pt-3 text-xs font-medium uppercase text-muted-foreground">Listas</h3>
        {listas.map((l) => {
          const count = tasks.filter((t) => t.lista_id === l.id && !t.concluida).length;
          return (
            <label key={l.id} className="flex items-center gap-3 rounded-full px-4 py-1.5 text-sm hover:bg-accent">
              <input type="checkbox" className="h-4 w-4 accent-[hsl(var(--primary))]" checked={!hidden.has(l.id)} onChange={(e) => setHidden((s) => { const n = new Set(s); if (e.target.checked) n.delete(l.id); else n.add(l.id); return n; })} />
              <span className="flex-1 truncate">{l.nome}</span>
              <span className="text-xs text-muted-foreground">{count}</span>
            </label>
          );
        })}
        <label className="flex items-center gap-3 rounded-full px-4 py-1.5 text-sm hover:bg-accent">
          <input type="checkbox" className="h-4 w-4 accent-[hsl(var(--primary))]" checked={showEvents} onChange={(e) => setShowEvents(e.target.checked)} />
          <span className="flex-1">Eventos da agenda</span>
        </label>
        {newList === null ? (
          <button type="button" onClick={() => setNewList('')} className="flex w-full items-center gap-3 rounded-full px-4 py-2 text-sm text-primary hover:bg-primary/10">
            <Plus className="h-4 w-4" /> Criar nova lista
          </button>
        ) : (
          <input
            autoFocus
            aria-label="Nome da nova lista"
            placeholder="Nome da lista"
            value={newList}
            onChange={(e) => setNewList(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newList.trim()) {
                actions.createLista(newList.trim());
                setNewList(null);
              }
              if (e.key === 'Escape') setNewList(null);
            }}
            onBlur={() => setNewList(null)}
            className={cn(fld, 'h-9 w-full')}
          />
        )}
      </nav>
      <div className="min-h-0 flex-1 overflow-auto p-4">
        {filter === 'estrela' ? (
          <section className="max-w-xl rounded-2xl border border-border bg-card p-3" aria-label="Com estrela">
            <h3 className="mb-2 text-base font-medium">Com estrela</h3>
            {starred.length === 0 ? (
              <p className="py-6 text-center text-sm text-muted-foreground">Nenhuma tarefa com estrela. Toque na estrela de uma tarefa para destacá-la aqui.</p>
            ) : (
              <ul>
                {starred.map((t) => (
                  <TaskRow key={t.id} t={t} indent={false} underDayHeader={false} listas={listas} actions={actions} place="canvas" struck={false} onAddSubtask={() => undefined} />
                ))}
              </ul>
            )}
          </section>
        ) : (
          <div className="flex h-full items-start gap-4">
            {listas
              .filter((l) => !hidden.has(l.id))
              .map((l) => (
                <div key={l.id} className="flex max-h-full w-[360px] shrink-0 flex-col">
                  <TaskListCard lista={l} tasks={tasks} listas={listas} actions={actions} today={today} place="canvas" showCompleted={showCompleted} />
                </div>
              ))}
            {showEvents && (
              <section className="flex max-h-full w-[360px] shrink-0 flex-col rounded-2xl border border-border bg-card p-3" aria-label="Eventos da agenda" data-testid="agenda-event-task-rows">
                <h3 className="mb-1 text-base font-medium">Eventos da agenda</h3>
                <p className="mb-2 text-xs text-muted-foreground">Seus eventos aparecem aqui como itens (somente leitura).</p>
                <div className="min-h-0 overflow-y-auto">
                  {eventRows.length === 0 && <p className="py-4 text-center text-sm text-muted-foreground">Nenhum evento no período visível.</p>}
                  {groupByDay(eventRows, today).map((g) => (
                    <div key={g.key}>
                      <h4 className="px-2 pt-3 text-xs font-medium text-muted-foreground">{g.label}</h4>
                      <ul>
                        {g.items.map((r) => (
                          <li key={r.key}>
                            <button type="button" onClick={() => actions.openEvent?.(r.eventoId)} className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm hover:bg-accent">
                              <CalendarDays className="h-4 w-4 shrink-0" style={{ color: r.cor }} aria-hidden />
                              <span className="flex-1 truncate">{r.titulo}</span>
                              <span className="text-xs text-muted-foreground">{r.hora ?? 'Dia inteiro'}</span>
                            </button>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
