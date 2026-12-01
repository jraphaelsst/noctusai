/**
 * Calendar organ -- detail popovers for an existing event / task (spec §5, §9.1).
 */
import { AlignLeft, Bell, CalendarDays, CheckCircle2, Copy, ListChecks, Lock, MapPin, MoreVertical, Pencil, Target, Trash2, Users } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import type { ContactActionRender } from './Guests';
import { VideoLink } from './QuickCreate';
import { describeRecurrence } from './recurrence';
import { formatHM, formatRange, longDate, minutesOfDay, parseHM, parseYmd, shortDate, TASK_BLOCK_MINUTES } from './time';
import type { Agenda, Evento, ListaTarefas, Notificacao, RespostaConvite, Tarefa } from './types';
import { FloatingPanel, IconButton, TextButton, type AnchorRect } from './ui';

const UNIT_LABEL: Record<Notificacao['unidade'], [string, string]> = {
  minutos: ['minuto', 'minutos'],
  horas: ['hora', 'horas'],
  dias: ['dia', 'dias'],
  semanas: ['semana', 'semanas'],
};

export function notificationLabel(n: Notificacao): string {
  const u = UNIT_LABEL[n.unidade][n.quantidade === 1 ? 0 : 1];
  return `${n.quantidade} ${u} antes${n.tipo === 'email' ? ' (e-mail)' : ''}`;
}

export function eventWhenLine(e: Evento): string {
  const ini = new Date(e.inicio);
  const fim = new Date(e.fim);
  if (e.dia_inteiro) return longDate(ini);
  const sameDay = ini.toDateString() === fim.toDateString();
  return sameDay ? `${longDate(ini)} · ${formatRange({ start: minutesOfDay(ini), end: minutesOfDay(fim) })}` : `${longDate(ini)}, ${formatHM(minutesOfDay(ini))} – ${longDate(fim)}, ${formatHM(minutesOfDay(fim))}`;
}

function Line({ icon, children }: { icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="flex gap-4 py-1.5 text-sm">
      <span className="mt-0.5 shrink-0 text-muted-foreground" aria-hidden>
        {icon}
      </span>
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}

function Menu({ items }: { items: { label: string; onSelect: () => void }[] }) {
  const [open, setOpen] = React.useState(false);
  return (
    <div className="relative">
      <IconButton label="Opções" onClick={() => setOpen((o) => !o)}>
        <MoreVertical className="h-4 w-4" />
      </IconButton>
      {open && (
        <ul role="menu" className="absolute right-0 top-10 z-10 min-w-48 rounded-md border border-border bg-popover py-1 shadow-lg">
          {items.map((it) => (
            <li key={it.label}>
              <button
                type="button"
                role="menuitem"
                className="w-full px-4 py-2 text-left text-sm hover:bg-accent"
                onClick={() => {
                  setOpen(false);
                  it.onSelect();
                }}
              >
                {it.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export interface EventDetailProps {
  evento: Evento;
  agendas: Agenda[];
  anchor: AnchorRect | null;
  meEmail?: string | null;
  onClose: () => void;
  onEdit: () => void;
  onDelete: () => void;
  onDuplicate: () => void;
  onCopyTo: (agendaId: string) => void;
  onRsvp?: (r: RespostaConvite) => void;
  renderContactAction?: ContactActionRender;
}

export function EventDetailPopover({ evento: e, agendas, anchor, meEmail, onClose, onEdit, onDelete, onDuplicate, onCopyTo, onRsvp, renderContactAction }: EventDetailProps) {
  const agenda = agendas.find((a) => a.id === e.agenda_id);
  const guests = e.convidados;
  const counts = { sim: 0, nao: 0, talvez: 0, pendente: 0 } as Record<RespostaConvite, number>;
  guests.forEach((g) => (counts[g.resposta] += 1));
  const summary = [counts.sim && `${counts.sim}: sim`, counts.nao && `${counts.nao}: não`, counts.talvez && `${counts.talvez}: talvez`, counts.pendente && `${counts.pendente}: pendente`].filter(Boolean).join(', ');
  const me = meEmail ? guests.find((g) => g.email.toLowerCase() === meEmail.toLowerCase() && !g.organizador) : null;
  const others = agendas.filter((a) => a.tipo === 'eventos' && a.propria && a.id !== e.agenda_id);
  return (
    <FloatingPanel
      anchor={anchor}
      width={448}
      label={`Evento: ${e.titulo || '(Sem título)'}`}
      onClose={onClose}
      testId="agenda-event-detail"
      actions={
        <>
        <IconButton label="Editar evento" onClick={onEdit} testId="agenda-detail-edit">
          <Pencil className="h-4 w-4" />
        </IconButton>
        <IconButton label="Excluir evento" onClick={onDelete} testId="agenda-detail-delete">
          <Trash2 className="h-4 w-4" />
        </IconButton>
        <Menu
          items={[
            { label: 'Imprimir', onSelect: () => window.print() },
            { label: 'Duplicar', onSelect: onDuplicate },
            ...others.map((a) => ({ label: `Copiar para ${a.nome}`, onSelect: () => onCopyTo(a.id) })),
          ]}
        />
        </>
      }
    >
      <div className="max-h-[70vh] overflow-y-auto px-5 pb-4">
        <div className="flex gap-4 py-2">
          <span className="mt-1.5 h-4 w-4 shrink-0 rounded" style={{ background: e.cor ?? agenda?.cor }} aria-hidden />
          <div>
            <h2 className="text-[22px] leading-tight">{e.titulo || '(Sem título)'}</h2>
            <p className="text-sm text-muted-foreground">{eventWhenLine(e)}</p>
            {e.recorrencia && <p className="text-sm text-muted-foreground">{describeRecurrence(e.recorrencia, new Date(e.inicio))}</p>}
          </div>
        </div>
        {e.link_video && <Line icon={<CalendarDays className="h-5 w-5" />}><VideoLink url={e.link_video} /></Line>}
        {e.local && <Line icon={<MapPin className="h-5 w-5" />}>{e.local}</Line>}
        {guests.length > 0 && (
          <Line icon={<Users className="h-5 w-5" />}>
            <div className="flex items-center justify-between">
              <span>
                <span className="block">
                  {guests.length} {guests.length === 1 ? 'convidado' : 'convidados'}
                </span>
                <span className="block text-xs text-muted-foreground">{summary}</span>
              </span>
              <IconButton label="Copiar e-mails dos convidados" onClick={() => void navigator.clipboard?.writeText(guests.map((g) => g.email).join(', '))}>
                <Copy className="h-4 w-4" />
              </IconButton>
            </div>
            <ul className="mt-1 space-y-0.5">
              {guests.map((g) => (
                <li key={g.email} className="flex items-center gap-2">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-muted text-xs uppercase">{(g.nome || g.email).slice(0, 1)}</span>
                  <span className="min-w-0 flex-1 truncate">
                    {g.nome || g.email}
                    {g.organizador && <span className="block text-xs text-muted-foreground">Organizador</span>}
                  </span>
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center" data-testid="agenda-guest-contact-slot">
                    {renderContactAction?.({ email: g.email, nome: g.nome })}
                  </span>
                </li>
              ))}
            </ul>
          </Line>
        )}
        {e.descricao && <Line icon={<AlignLeft className="h-5 w-5" />}><p className="whitespace-pre-wrap">{e.descricao}</p></Line>}
        {e.notificacoes.length > 0 && (
          <Line icon={<Bell className="h-5 w-5" />}>
            <ul>
              {e.notificacoes.map((n, i) => (
                <li key={i}>{notificationLabel(n)}</li>
              ))}
            </ul>
          </Line>
        )}
        <Line icon={<CalendarDays className="h-5 w-5" />}>
          {agenda?.nome ?? 'Agenda'}
          <span className="block text-xs text-muted-foreground">
            {e.disponibilidade === 'ocupado' ? 'Ocupado' : 'Livre'} · {e.visibilidade === 'padrao' ? 'Visibilidade padrão' : e.visibilidade === 'publico' ? 'Público' : 'Particular'}
          </span>
        </Line>
      </div>
      {me && onRsvp && (
        <div className="flex items-center gap-2 border-t border-border px-5 py-3 text-sm">
          <span className="mr-2">Você vai?</span>
          {(['sim', 'nao', 'talvez'] as const).map((r) => (
            <button key={r} type="button" aria-pressed={me.resposta === r} onClick={() => onRsvp(r)} className={cn('rounded-full border px-3 py-1', me.resposta === r ? 'border-primary bg-primary/15' : 'border-border hover:bg-accent')}>
              {r === 'sim' ? 'Sim' : r === 'nao' ? 'Não' : 'Talvez'}
            </button>
          ))}
        </div>
      )}
    </FloatingPanel>
  );
}

export interface TaskDetailProps {
  tarefa: Tarefa;
  listas: ListaTarefas[];
  tasksAgenda?: Agenda;
  anchor: AnchorRect | null;
  onClose: () => void;
  onEdit: () => void;
  onDelete: () => void;
  onToggle: () => void;
  onOpenList?: (listaId: string) => void;
}

export function taskWhenLine(t: Tarefa): string | null {
  if (!t.data) return null;
  const d = longDate(parseYmd(t.data));
  const hm = t.hora ? parseHM(t.hora) : null;
  return hm == null ? d : `${d} · ${formatRange({ start: hm, end: hm + TASK_BLOCK_MINUTES })}`;
}

export function TaskDetailPopover({ tarefa: t, listas, tasksAgenda, anchor, onClose, onEdit, onDelete, onToggle, onOpenList }: TaskDetailProps) {
  const lista = listas.find((l) => l.id === t.lista_id);
  const when = taskWhenLine(t);
  return (
    <FloatingPanel
      anchor={anchor}
      width={420}
      label={`Tarefa: ${t.titulo || '(Sem título)'}`}
      onClose={onClose}
      testId="agenda-task-detail"
      actions={
        <>
          <IconButton label="Editar tarefa" onClick={onEdit}>
            <Pencil className="h-4 w-4" />
          </IconButton>
          <IconButton label="Excluir tarefa" onClick={onDelete} testId="agenda-detail-delete">
            <Trash2 className="h-4 w-4" />
          </IconButton>
        </>
      }
    >
      <div className="px-5 pb-2">
        <div className="flex gap-4 py-2">
          <span className="mt-1.5 h-4 w-4 shrink-0 rounded" style={{ background: tasksAgenda?.cor }} aria-hidden />
          <div>
            <h2 className={cn('text-[22px] leading-tight', t.concluida && 'line-through')}>{t.titulo || '(Sem título)'}</h2>
            {when && <p className="text-sm text-muted-foreground">{when}</p>}
          </div>
        </div>
        {t.prazo && <Line icon={<Target className="h-5 w-5" />}>Data de conclusão: {shortDate(parseYmd(t.prazo))}</Line>}
        {t.concluida && t.concluida_em && <Line icon={<CheckCircle2 className="h-5 w-5" />}>Conclusão: {shortDate(new Date(t.concluida_em))}</Line>}
        {t.detalhes && <Line icon={<AlignLeft className="h-5 w-5" />}><p className="whitespace-pre-wrap">{t.detalhes}</p></Line>}
        <Line icon={<ListChecks className="h-5 w-5" />}>
          <button type="button" className="text-primary hover:underline" onClick={() => onOpenList?.(t.lista_id)}>
            {lista?.nome ?? 'Minhas tarefas'}
          </button>
        </Line>
        <Line icon={<CalendarDays className="h-5 w-5" />}>{tasksAgenda?.nome ?? 'Tarefas'}</Line>
        <Line icon={<Lock className="h-5 w-5" />}>Livre · Particular</Line>
      </div>
      <div className="flex justify-end border-t border-border px-5 py-3">
        <TextButton onClick={onToggle} testId="agenda-task-toggle">
          {t.concluida ? 'Marcar como não concluída' : 'Marcar como concluída'}
        </TextButton>
      </div>
    </FloatingPanel>
  );
}
