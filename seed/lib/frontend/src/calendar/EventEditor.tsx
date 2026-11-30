/**
 * `<EventEditor/>` -- the full editor ("Mais opções", spec §4): replaces the grid; × cancels (asks "Descartar
 * alterações?" when dirty); Salvar / Ctrl+S / Ctrl+Enter saves. When row (dates, 15-min time lists with durations,
 * Dia inteiro, Fuso horário dialog, repeat presets + custom dialog); Detalhes tab (video link, location,
 * notifications rows, calendar, colour, Ocupado/Livre, visibility, description); guests column with permissions.
 */
import { Bell, Briefcase, CalendarDays, Eye, MapPin, Palette, Plus, Video, X } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import { RecurrenceDialog, TimezoneDialog } from './Dialogs';
import type { Draft } from './draft';
import { GuestEditor, type ContactActionRender } from './Guests';
import type { AgendaHooks } from './hooks';
import type { GridItem } from './items';
import { fieldCls, newVideoLink, VideoLink, WhenFields } from './QuickCreate';
import { cardHeight, cardTop, formatRange, HOUR_PX, longDate, parseYmd } from './time';
import type { Agenda, AgendaConfig, Notificacao, NotificacaoTipo, NotificacaoUnidade } from './types';
import { IconButton, Modal, PillTabs, TextButton } from './ui';

/** Event colour palette: seed tokens only (the reference's swatches are not used). */
export const EVENT_COLORS: { value: string; label: string }[] = [
  { value: 'hsl(var(--chart-1))', label: 'Azul' },
  { value: 'hsl(var(--chart-2))', label: 'Verde-azulado' },
  { value: 'hsl(var(--chart-3))', label: 'Âmbar' },
  { value: 'hsl(var(--chart-4))', label: 'Roxo' },
  { value: 'hsl(var(--chart-5))', label: 'Vermelho' },
  { value: 'hsl(var(--chart-6))', label: 'Ciano' },
  { value: 'hsl(var(--chart-7))', label: 'Magenta' },
  { value: 'hsl(var(--chart-8))', label: 'Oliva' },
  { value: 'hsl(var(--primary))', label: 'Primária' },
  { value: 'hsl(var(--destructive))', label: 'Destaque' },
  { value: 'hsl(var(--success))', label: 'Sucesso' },
  { value: 'hsl(var(--warning))', label: 'Atenção' },
];

const UNITS: { value: NotificacaoUnidade; label: string }[] = [
  { value: 'minutos', label: 'minutos' },
  { value: 'horas', label: 'horas' },
  { value: 'dias', label: 'dias' },
  { value: 'semanas', label: 'semanas' },
];

export function NotificationsEditor({ value, onChange }: { value: Notificacao[]; onChange: (v: Notificacao[]) => void }) {
  const set = (i: number, p: Partial<Notificacao>) => onChange(value.map((n, j) => (j === i ? { ...n, ...p } : n)));
  return (
    <div className="space-y-2" data-testid="agenda-notifications">
      {value.map((n, i) => (
        <div key={i} className="flex flex-wrap items-center gap-2">
          <select aria-label={`Tipo da notificação ${i + 1}`} className={fieldCls} value={n.tipo} onChange={(e) => set(i, { tipo: e.target.value as NotificacaoTipo })}>
            <option value="notificacao">Notificação</option>
            <option value="email">E-mail</option>
          </select>
          <input type="number" min={0} max={9999} aria-label={`Quantidade da notificação ${i + 1}`} className={cn(fieldCls, 'w-20')} value={n.quantidade} onChange={(e) => set(i, { quantidade: Math.max(0, Number(e.target.value) || 0) })} />
          <select aria-label={`Unidade da notificação ${i + 1}`} className={fieldCls} value={n.unidade} onChange={(e) => set(i, { unidade: e.target.value as NotificacaoUnidade })}>
            {UNITS.map((u) => (
              <option key={u.value} value={u.value}>
                {u.label}
              </option>
            ))}
          </select>
          <IconButton label={`Remover notificação ${i + 1}`} onClick={() => onChange(value.filter((_, j) => j !== i))}>
            <X className="h-4 w-4" />
          </IconButton>
        </div>
      ))}
      <button type="button" onClick={() => onChange([...value, { tipo: 'notificacao', quantidade: 30, unidade: 'minutos' }])} className="inline-flex items-center gap-1 rounded-full px-2 py-1 text-sm text-primary hover:bg-primary/10">
        <Plus className="h-4 w-4" /> Adicionar notificação
      </button>
    </div>
  );
}

export function ColorPicker({ value, calendarColor, onChange }: { value: string | null; calendarColor: string; onChange: (c: string | null) => void }) {
  return (
    <div className="flex flex-wrap items-center gap-2" role="radiogroup" aria-label="Cor do evento">
      <button type="button" role="radio" aria-checked={value === null} onClick={() => onChange(null)} className={cn('flex items-center gap-1 rounded-full border px-2 py-1 text-xs', value === null ? 'border-ring' : 'border-border')}>
        <span className="h-3 w-3 rounded-full" style={{ background: calendarColor }} /> Padrão
      </button>
      {EVENT_COLORS.map((c) => (
        <button key={c.value} type="button" role="radio" aria-checked={value === c.value} aria-label={c.label} title={c.label} onClick={() => onChange(c.value)} className={cn('h-6 w-6 rounded-full ring-offset-2 ring-offset-card', value === c.value && 'ring-2 ring-ring')} style={{ background: c.value }} />
      ))}
      <label className="flex items-center gap-1 text-xs text-muted-foreground">
        Personalizada
        <input type="color" aria-label="Cor personalizada" className="h-6 w-8 cursor-pointer rounded border border-border bg-transparent" value={value?.startsWith('#') ? value : '#3366cc'} onChange={(e) => onChange(e.target.value)} />
      </label>
    </div>
  );
}

export interface EventEditorProps {
  hooks: AgendaHooks;
  initial: Draft;
  agendas: Agenda[];
  config: AgendaConfig;
  organizer: { email: string; nome?: string | null } | null;
  /** The day's other items (for the "Encontrar um horário" timeline). */
  dayItems: GridItem[];
  renderContactAction?: ContactActionRender;
  onCancel: () => void;
  onSave: (d: Draft) => void;
  saving?: boolean;
}

export function EventEditor({ hooks, initial, agendas, config, organizer, dayItems, renderContactAction, onCancel, onSave, saving }: EventEditorProps) {
  const [d, setD] = React.useState<Draft>(initial);
  const [tab, setTab] = React.useState<'detalhes' | 'horario'>('detalhes');
  const [custom, setCustom] = React.useState(false);
  const [tz, setTz] = React.useState(false);
  const [confirmDiscard, setConfirmDiscard] = React.useState(false);
  const dirty = JSON.stringify(d) !== JSON.stringify(initial);
  const agenda = agendas.find((a) => a.id === d.agenda_id);
  const titleRef = React.useRef<HTMLInputElement>(null);
  const latest = React.useRef({ d, dirty });
  latest.current = { d, dirty };

  React.useEffect(() => titleRef.current?.focus(), []);
  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && (e.key === 's' || e.key === 'Enter')) {
        e.preventDefault();
        e.stopPropagation();
        onSave(latest.current.d);
      } else if (e.key === 'Escape' && !document.querySelector('[role="dialog"][data-state="open"]')) {
        e.stopPropagation();
        cancel();
      }
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const cancel = () => (latest.current.dirty ? setConfirmDiscard(true) : onCancel());
  const setGuests = (convidados: Draft['convidados']) =>
    setD((x) => ({ ...x, convidados, link_video: x.convidados.length === 0 && convidados.length > 0 && config.video_automatico && !x.link_video ? newVideoLink() : x.link_video }));

  return (
    <div className="flex h-full min-h-0 flex-col bg-card" data-testid="agenda-editor" role="region" aria-label="Editar evento">
      <div className="flex items-center gap-3 border-b border-border px-4 py-3">
        <IconButton label="Cancelar" onClick={cancel}>
          <X className="h-5 w-5" />
        </IconButton>
        <input
          ref={titleRef}
          aria-label="Título"
          placeholder="Adicionar título"
          value={d.titulo}
          onChange={(e) => setD({ ...d, titulo: e.target.value })}
          className="min-w-0 flex-1 border-b-2 border-border bg-transparent py-1 text-2xl outline-hidden placeholder:text-muted-foreground focus:border-primary"
        />
        <TextButton primary onClick={() => onSave(d)} disabled={saving} testId="agenda-editor-save">
          Salvar
        </TextButton>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto max-w-6xl space-y-4 px-6 py-4">
          <div className="space-y-2">
            <WhenFields draft={d} onChange={setD} onCustom={() => setCustom(true)} />
            <button type="button" onClick={() => setTz(true)} className="text-sm text-primary hover:underline">
              Fuso horário{d.fuso_horario ? ` (${d.fuso_horario.replace(/_/g, ' ')}${d.fuso_horario_fim ? ` → ${d.fuso_horario_fim.replace(/_/g, ' ')}` : ''})` : ''}
            </button>
          </div>
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
            <div className="space-y-4">
              <PillTabs
                label="Seções"
                value={tab}
                onChange={(v) => setTab(v as typeof tab)}
                options={[
                  { value: 'detalhes', label: 'Detalhes do evento' },
                  { value: 'horario', label: 'Encontrar um horário' },
                ]}
              />
              {tab === 'detalhes' ? (
                <div className="space-y-4">
                  <Field icon={<Video className="h-5 w-5" />} label="Videoconferência">
                    {d.link_video ? (
                      <VideoLink url={d.link_video} onRemove={() => setD({ ...d, link_video: null })} />
                    ) : (
                      <button type="button" onClick={() => setD({ ...d, link_video: newVideoLink() })} className="rounded-full border border-border px-3 py-1 text-sm hover:bg-accent">
                        Adicionar videoconferência
                      </button>
                    )}
                  </Field>
                  <Field icon={<MapPin className="h-5 w-5" />} label="Local">
                    <input aria-label="Local" placeholder="Adicionar local" className={cn(fieldCls, 'w-full')} value={d.local} onChange={(e) => setD({ ...d, local: e.target.value })} />
                  </Field>
                  <Field icon={<Bell className="h-5 w-5" />} label="Notificações">
                    <NotificationsEditor value={d.notificacoes} onChange={(notificacoes) => setD({ ...d, notificacoes })} />
                  </Field>
                  <Field icon={<CalendarDays className="h-5 w-5" />} label="Agenda">
                    <select aria-label="Agenda" className={fieldCls} value={d.agenda_id} onChange={(e) => setD({ ...d, agenda_id: e.target.value })}>
                      {agendas
                        .filter((a) => a.tipo === 'eventos' && a.propria)
                        .map((a) => (
                          <option key={a.id} value={a.id}>
                            {a.nome}
                          </option>
                        ))}
                    </select>
                  </Field>
                  <Field icon={<Palette className="h-5 w-5" />} label="Cor">
                    <ColorPicker value={d.cor} calendarColor={agenda?.cor ?? 'hsl(var(--primary))'} onChange={(cor) => setD({ ...d, cor })} />
                  </Field>
                  <Field icon={<Briefcase className="h-5 w-5" />} label="Disponibilidade">
                    <select aria-label="Disponibilidade" className={fieldCls} value={d.disponibilidade} onChange={(e) => setD({ ...d, disponibilidade: e.target.value as Draft['disponibilidade'] })}>
                      <option value="ocupado">Ocupado</option>
                      <option value="livre">Livre</option>
                    </select>
                  </Field>
                  <Field icon={<Eye className="h-5 w-5" />} label="Visibilidade">
                    <select aria-label="Visibilidade" className={fieldCls} value={d.visibilidade} onChange={(e) => setD({ ...d, visibilidade: e.target.value as Draft['visibilidade'] })} aria-describedby="vis-help">
                      <option value="padrao">Visibilidade padrão</option>
                      <option value="publico">Público</option>
                      <option value="particular">Particular</option>
                    </select>
                    <p id="vis-help" className="mt-1 text-xs text-muted-foreground">
                      Particular: quem vê sua agenda vê só “Ocupado”, sem os detalhes.
                    </p>
                  </Field>
                  <label className="block">
                    <span className="mb-1 block text-sm font-medium">Descrição</span>
                    <textarea aria-label="Descrição" placeholder="Adicionar descrição" className="min-h-32 w-full rounded-md border border-input bg-background p-3 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring" value={d.descricao} onChange={(e) => setD({ ...d, descricao: e.target.value })} />
                  </label>
                </div>
              ) : (
                <FindATime draft={d} items={dayItems} />
              )}
            </div>
            <aside className="space-y-2">
              <h2 className="text-sm font-medium">Convidados</h2>
              <GuestEditor hooks={hooks} organizer={organizer} value={d.convidados} onChange={setGuests} permissoes={d.permissoes} onPermissoes={(permissoes) => setD({ ...d, permissoes })} renderContactAction={renderContactAction} />
            </aside>
          </div>
        </div>
      </div>
      <RecurrenceDialog
        open={custom}
        date={parseYmd(d.day)}
        value={d.recorrencia}
        onCancel={() => setCustom(false)}
        onDone={(recorrencia) => {
          setCustom(false);
          setD({ ...d, recorrencia });
        }}
      />
      <TimezoneDialog
        open={tz}
        start={d.fuso_horario}
        end={d.fuso_horario_fim}
        current={config.fuso_horario}
        onCancel={() => setTz(false)}
        onDone={(s, e) => {
          setTz(false);
          setD({ ...d, fuso_horario: s, fuso_horario_fim: e });
        }}
      />
      <Modal
        open={confirmDiscard}
        onOpenChange={setConfirmDiscard}
        title="Descartar alterações?"
        footer={
          <>
            <TextButton onClick={() => setConfirmDiscard(false)}>Continuar editando</TextButton>
            <TextButton primary onClick={onCancel}>
              Descartar
            </TextButton>
          </>
        }
      />
    </div>
  );
}

function Field({ icon, label, children }: { icon: React.ReactNode; label: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-4">
      <span className="mt-2 text-muted-foreground" aria-hidden>
        {icon}
      </span>
      <div className="min-w-0 flex-1">
        <span className="sr-only">{label}</span>
        {children}
      </div>
    </div>
  );
}

/** The organiser's day around the proposed slot (guests' free/busy is not exposed by the backend yet). */
function FindATime({ draft, items }: { draft: Draft; items: GridItem[] }) {
  const ref = React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(() => {
    if (ref.current) ref.current.scrollTop = Math.max(0, (draft.start / 60 - 2) * HOUR_PX);
  }, [draft.start]);
  const guests = draft.convidados.filter((g) => !g.organizador);
  return (
    <div className="space-y-2" data-testid="agenda-find-time">
      <p className="text-sm text-muted-foreground">
        {longDate(parseYmd(draft.day))} · sua agenda. {guests.length ? `A disponibilidade de ${guests.length === 1 ? 'convidado' : 'convidados'} ainda não pode ser mostrada.` : 'Adicione convidados ao lado.'}
      </p>
      <div ref={ref} className="relative h-80 overflow-y-auto rounded-md border border-border">
        <div className="relative" style={{ height: HOUR_PX * 24, backgroundImage: 'linear-gradient(to bottom, hsl(var(--border)) 1px, transparent 1px)', backgroundSize: `100% ${HOUR_PX}px` }}>
          {items
            .filter((i) => !i.allDay && i.id !== draft.id)
            .map((i) => (
              <div key={i.key} className="absolute left-14 right-24 overflow-hidden rounded px-2 text-xs text-white" style={{ top: cardTop(i.start), height: cardHeight(i.end - i.start), background: i.cor }}>
                {i.titulo}
              </div>
            ))}
          {!draft.allDay && (
            <div className="absolute left-14 right-2 rounded border-2 border-primary bg-primary/15 px-2 text-xs" style={{ top: cardTop(draft.start), height: cardHeight(draft.end - draft.start) }}>
              {draft.titulo || '(Sem título)'} · {formatRange(draft)}
            </div>
          )}
          {Array.from({ length: 23 }, (_, h) => (
            <span key={h} className="absolute left-2 -translate-y-1/2 text-[10px] text-muted-foreground" style={{ top: (h + 1) * HOUR_PX }}>
              {String(h + 1).padStart(2, '0')}:00
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
