/**
 * `<QuickCreate/>` -- the quick-create popover (spec §3.3-3.5): title (autofocused; typing live-updates the draft on
 * the grid), Evento | Tarefa pill tabs (the title survives a switch), the per-tab rows that expand inline, and the
 * footer (Mais opções + Salvar for events, Salvar only for tasks).
 */
import { AlignLeft, CalendarDays, Clock, Copy, ListChecks, MapPin, Users, Video, X } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import { defaultPrazo, switchKind, type Draft } from './draft';
import { RecurrenceDialog } from './Dialogs';
import { GuestEditor, type ContactActionRender } from './Guests';
import type { AgendaHooks } from './hooks';
import { describeRecurrence, recurrencePresets, presetKeyOf } from './recurrence';
import { endTimeOptions, formatRange, longDate, parseYmd, shortDate, startTimeOptions } from './time';
import type { Agenda, AgendaConfig, ListaTarefas } from './types';
import { FloatingPanel, PillTabs, TextButton, type AnchorRect } from './ui';

export interface QuickCreateProps {
  hooks: AgendaHooks;
  draft: Draft;
  onChange: (d: Draft) => void;
  onSave: () => void;
  onMore: () => void;
  onClose: () => void;
  anchor: AnchorRect | null;
  agendas: Agenda[];
  listas: ListaTarefas[];
  config: AgendaConfig;
  organizer: { email: string; nome?: string | null } | null;
  renderContactAction?: ContactActionRender;
  ignoreOutside?: (t: Node) => boolean;
}

export function newVideoLink(): string {
  const id = Math.random().toString(36).slice(2, 6) + '-' + Math.random().toString(36).slice(2, 6) + '-' + Math.random().toString(36).slice(2, 6);
  return `https://meet.jit.si/noctus-${id}`;
}

function Row({ icon, children, onClick, expanded, label }: { icon: React.ReactNode; children: React.ReactNode; onClick?: () => void; expanded?: boolean; label?: string }) {
  const body = (
    <>
      <span className="mt-0.5 shrink-0 text-muted-foreground">{icon}</span>
      <span className="min-w-0 flex-1 text-left text-sm">{children}</span>
    </>
  );
  if (onClick && !expanded) {
    return (
      <button type="button" onClick={onClick} aria-label={label} className="flex w-full gap-4 rounded-md px-2 py-2 hover:bg-accent/60 focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring">
        {body}
      </button>
    );
  }
  return <div className="flex w-full gap-4 px-2 py-2">{body}</div>;
}

export const fieldCls = 'h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring';

/** Date + time + all-day + repeat, inline. */
export function WhenFields({ draft, onChange, compact, onCustom }: { draft: Draft; onChange: (d: Draft) => void; compact?: boolean; onCustom: () => void }) {
  const date = parseYmd(draft.day);
  const presets = recurrencePresets(date);
  const key = presetKeyOf(draft.recorrencia, date);
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <input type="date" aria-label="Data" className={fieldCls} value={draft.day} onChange={(e) => e.target.value && onChange({ ...draft, day: e.target.value, endDay: e.target.value > draft.endDay ? e.target.value : draft.endDay })} />
        {!draft.allDay && (
          <>
            <select
              aria-label="Hora de início"
              className={fieldCls}
              value={draft.start}
              onChange={(e) => {
                const start = Number(e.target.value);
                onChange({ ...draft, start, end: start + (draft.end - draft.start) });
              }}
            >
              {startTimeOptions().map((o) => (
                <option key={o.minutes} value={o.minutes}>
                  {o.label}
                </option>
              ))}
            </select>
            {draft.kind === 'evento' && (
              <>
                <span className="text-sm text-muted-foreground">até</span>
                <select aria-label="Hora de término" className={fieldCls} value={draft.end} onChange={(e) => onChange({ ...draft, end: Number(e.target.value) })}>
                  {endTimeOptions(draft.start).map((o) => (
                    <option key={o.minutes} value={o.minutes}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </>
            )}
          </>
        )}
        {!compact && draft.kind === 'evento' && (
          <input type="date" aria-label="Data de término" className={fieldCls} value={draft.endDay} min={draft.day} onChange={(e) => e.target.value && onChange({ ...draft, endDay: e.target.value })} />
        )}
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" className="h-4 w-4 accent-[hsl(var(--primary))]" checked={draft.allDay} onChange={(e) => onChange({ ...draft, allDay: e.target.checked })} />
          Dia inteiro
        </label>
        <select
          aria-label="Repetição"
          className={fieldCls}
          value={key}
          onChange={(e) => {
            const p = presets.find((x) => x.key === e.target.value)!;
            if (p.key === 'personalizar') onCustom();
            else onChange({ ...draft, recorrencia: p.rule });
          }}
        >
          {presets.map((p) => (
            <option key={p.key} value={p.key}>
              {p.key === 'personalizar' && key === 'personalizar' && draft.recorrencia ? describeRecurrence(draft.recorrencia, date) : p.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}

export function whenSummary(d: Draft): string {
  const date = longDate(parseYmd(d.day));
  if (d.allDay) return d.endDay !== d.day ? `${date} – ${longDate(parseYmd(d.endDay))}` : date;
  return `${date} ${formatRange({ start: d.start, end: d.kind === 'tarefa' ? d.start + 30 : d.end })}`;
}

export function QuickCreate(props: QuickCreateProps) {
  const { hooks, draft, onChange, onSave, onMore, onClose, anchor, agendas, listas, config, organizer, renderContactAction, ignoreOutside } = props;
  const [open, setOpen] = React.useState<Record<string, boolean>>({});
  const [custom, setCustom] = React.useState(false);
  const toggle = (k: string) => setOpen((o) => ({ ...o, [k]: true }));
  const agenda = agendas.find((a) => a.id === draft.agenda_id);
  const repeat = describeRecurrence(draft.recorrencia, parseYmd(draft.day));
  const ownAgendas = agendas.filter((a) => a.tipo === 'eventos' && a.propria);

  const setGuests = (convidados: Draft['convidados']) => {
    const first = draft.convidados.length === 0 && convidados.length > 0;
    onChange({ ...draft, convidados, link_video: first && config.video_automatico && !draft.link_video ? newVideoLink() : draft.link_video });
  };

  return (
    <FloatingPanel anchor={anchor} width={557} estimatedHeight={547} label="Criar" onClose={onClose} draggable testId="agenda-quick-create" ignoreOutside={ignoreOutside}>
      <form
        className="flex min-h-0 flex-1 flex-col"
        onSubmit={(e) => {
          e.preventDefault();
          onSave();
        }}
      >
        <div className="min-h-0 flex-1 space-y-3 overflow-y-auto px-6 pb-2">
          <input
            data-autofocus
            aria-label="Título"
            placeholder="Adicionar título"
            value={draft.titulo}
            onChange={(e) => onChange({ ...draft, titulo: e.target.value })}
            className="w-full border-b-2 border-transparent bg-transparent py-2 text-2xl outline-hidden placeholder:text-muted-foreground focus:border-primary"
          />
          <PillTabs
            label="Tipo"
            value={draft.kind}
            onChange={(k) => onChange(switchKind(draft, k))}
            options={[
              { value: 'evento', label: 'Evento' },
              { value: 'tarefa', label: 'Tarefa' },
            ]}
          />
          <div className="space-y-0.5">
            {draft.kind === 'evento' ? (
              <>
                <Row icon={<Clock className="h-5 w-5" />} onClick={() => toggle('when')} expanded={open.when} label="Editar data e hora">
                  {open.when ? (
                    <WhenFields draft={draft} onChange={onChange} compact onCustom={() => setCustom(true)} />
                  ) : (
                    <>
                      <span className="block">{whenSummary(draft)}</span>
                      <span className="block text-xs text-muted-foreground">Fuso horário · {repeat}</span>
                    </>
                  )}
                </Row>
                <Row icon={<Users className="h-5 w-5" />} onClick={() => toggle('guests')} expanded={open.guests || draft.convidados.length > 0} label="Adicionar convidados">
                  {open.guests || draft.convidados.length > 0 ? (
                    <div className="space-y-2">
                      <GuestEditor
                        hooks={hooks}
                        organizer={organizer}
                        value={draft.convidados}
                        onChange={setGuests}
                        permissoes={draft.permissoes}
                        onPermissoes={(permissoes) => onChange({ ...draft, permissoes })}
                        renderContactAction={renderContactAction}
                        autoFocus
                      />
                      {draft.convidados.length > 0 && (
                        <button type="button" onClick={onMore} className="rounded-full border border-border px-3 py-1 text-sm hover:bg-accent">
                          Encontrar um horário
                        </button>
                      )}
                    </div>
                  ) : (
                    'Adicionar convidados'
                  )}
                </Row>
                <Row icon={<Video className="h-5 w-5" />} onClick={() => onChange({ ...draft, link_video: newVideoLink() })} expanded={!!draft.link_video} label="Adicionar videoconferência">
                  {draft.link_video ? <VideoLink url={draft.link_video} onRemove={() => onChange({ ...draft, link_video: null })} /> : 'Adicionar videoconferência'}
                </Row>
                <Row icon={<MapPin className="h-5 w-5" />} onClick={() => toggle('local')} expanded={open.local || !!draft.local} label="Adicionar local">
                  {open.local || draft.local ? <input autoFocus aria-label="Local" placeholder="Adicionar local" className={cn(fieldCls, 'w-full')} value={draft.local} onChange={(e) => onChange({ ...draft, local: e.target.value })} /> : 'Adicionar local'}
                </Row>
                <Row icon={<AlignLeft className="h-5 w-5" />} onClick={() => toggle('desc')} expanded={open.desc || !!draft.descricao} label="Adicionar descrição">
                  {open.desc || draft.descricao ? (
                    <textarea autoFocus aria-label="Descrição" placeholder="Adicionar descrição" className="min-h-20 w-full rounded-md border border-input bg-background p-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring" value={draft.descricao} onChange={(e) => onChange({ ...draft, descricao: e.target.value })} />
                  ) : (
                    'Adicionar descrição ou anexo'
                  )}
                </Row>
                <Row icon={<CalendarDays className="h-5 w-5" />}>
                  <span className="flex items-center gap-2">
                    <span className="h-3 w-3 rounded-full" style={{ background: draft.cor ?? agenda?.cor }} aria-hidden />
                    <select aria-label="Agenda" className="rounded bg-transparent text-sm hover:bg-accent" value={draft.agenda_id} onChange={(e) => onChange({ ...draft, agenda_id: e.target.value })}>
                      {ownAgendas.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.nome}
                        </option>
                      ))}
                    </select>
                  </span>
                  <span className="block text-xs text-muted-foreground">
                    {draft.disponibilidade === 'ocupado' ? 'Ocupado' : 'Livre'} · {draft.visibilidade === 'padrao' ? 'Visibilidade padrão' : draft.visibilidade === 'publico' ? 'Público' : 'Particular'} · {draft.notificacoes.length} {draft.notificacoes.length === 1 ? 'notificação' : 'notificações'}
                  </span>
                </Row>
              </>
            ) : (
              <>
                <Row icon={<Clock className="h-5 w-5" />} onClick={() => toggle('when')} expanded={open.when} label="Editar data e hora">
                  {open.when ? (
                    <WhenFields draft={draft} onChange={onChange} compact onCustom={() => setCustom(true)} />
                  ) : (
                    <>
                      <span className="block">{whenSummary(draft)}</span>
                      <span className="block text-xs text-muted-foreground">{repeat}</span>
                    </>
                  )}
                </Row>
                <Row icon={<CalendarDays className="h-5 w-5" />} onClick={() => onChange({ ...draft, prazo: defaultPrazo(draft) })} expanded={!!draft.prazo} label="Adicionar prazo">
                  {draft.prazo ? (
                    <span className="flex flex-wrap items-center gap-2">
                      Data de entrega
                      <span className="inline-flex items-center gap-1 rounded-full border border-border px-2 py-0.5">
                        <input type="date" aria-label="Data de entrega" className="bg-transparent text-sm" value={draft.prazo} onChange={(e) => onChange({ ...draft, prazo: e.target.value || null })} />
                        <button type="button" aria-label="Remover prazo" onClick={() => onChange({ ...draft, prazo: null })} className="rounded-full p-0.5 hover:bg-accent">
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </span>
                      <span className="text-xs text-muted-foreground">{shortDate(parseYmd(draft.prazo))}</span>
                    </span>
                  ) : (
                    'Adicionar prazo'
                  )}
                </Row>
                <Row icon={<AlignLeft className="h-5 w-5" />} onClick={() => toggle('desc')} expanded={open.desc || !!draft.descricao} label="Adicionar descrição">
                  {open.desc || draft.descricao ? (
                    <textarea autoFocus aria-label="Descrição" placeholder="Adicionar descrição" className="min-h-20 w-full rounded-md border border-input bg-background p-2 text-sm" value={draft.descricao} onChange={(e) => onChange({ ...draft, descricao: e.target.value })} />
                  ) : (
                    'Adicionar descrição'
                  )}
                </Row>
                <Row icon={<ListChecks className="h-5 w-5" />}>
                  <select aria-label="Lista" className="rounded bg-transparent text-sm hover:bg-accent" value={draft.lista_id} onChange={(e) => onChange({ ...draft, lista_id: e.target.value })}>
                    {listas.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.nome}
                      </option>
                    ))}
                  </select>
                </Row>
                <Row icon={<CalendarDays className="h-5 w-5" />}>
                  <span className="block">{agendas.find((a) => a.tipo === 'tarefas')?.nome ?? 'Tarefas'}</span>
                  <span className="block text-xs text-muted-foreground">Livre · Particular</span>
                </Row>
              </>
            )}
          </div>
        </div>
        <div className="flex justify-end gap-2 border-t border-border px-6 py-3">
          {draft.kind === 'evento' && <TextButton onClick={onMore}>Mais opções</TextButton>}
          <TextButton primary type="submit" testId="agenda-save">
            Salvar
          </TextButton>
        </div>
      </form>
      <RecurrenceDialog
        open={custom}
        date={parseYmd(draft.day)}
        value={draft.recorrencia}
        onCancel={() => setCustom(false)}
        onDone={(recorrencia) => {
          setCustom(false);
          onChange({ ...draft, recorrencia });
        }}
      />
    </FloatingPanel>
  );
}

export function VideoLink({ url, onRemove }: { url: string; onRemove?: () => void }) {
  const [copied, setCopied] = React.useState(false);
  return (
    <span className="flex items-center gap-2">
      <a href={url} target="_blank" rel="noreferrer noopener" className="truncate text-primary underline-offset-2 hover:underline">
        {url.replace(/^https?:\/\//, '')}
      </a>
      <button
        type="button"
        aria-label="Copiar link da videoconferência"
        onClick={() => {
          void navigator.clipboard?.writeText(url).then(() => setCopied(true));
        }}
        className="rounded-full p-1 text-muted-foreground hover:bg-accent"
      >
        <Copy className="h-4 w-4" />
      </button>
      {copied && <span className="text-xs text-muted-foreground">Copiado</span>}
      {onRemove && (
        <button type="button" aria-label="Remover videoconferência" onClick={onRemove} className="rounded-full p-1 text-muted-foreground hover:bg-accent">
          <X className="h-4 w-4" />
        </button>
      )}
    </span>
  );
}
