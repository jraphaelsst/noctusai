/**
 * Calendar organ -- guests (spec §3.4, §3.5, §6, §7): autocomplete input, guest list (organiser first), the three
 * permission checkboxes (off, on, on), and the "send e-mails to the guests?" dialog (Voltar · Não enviar · Enviar).
 * Each guest row carries a `renderContactAction` slot (the host plugs its WhatsApp chat button there).
 */
import { CheckCircle2, ChevronDown, X } from 'lucide-react';
import * as React from 'react';

import { cn } from '../utils';
import type { AgendaHooks } from './hooks';
import type { Contato, Convidado, EnvioConvidados, PermissoesConvidados } from './types';
import { Modal, TextButton } from './ui';

export type ContactActionRender = (guest: { email: string; nome?: string | null; telefone?: string | null }) => React.ReactNode;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export interface GuestEditorProps {
  hooks: AgendaHooks;
  organizer: { email: string; nome?: string | null } | null;
  value: Convidado[];
  onChange: (v: Convidado[]) => void;
  permissoes: PermissoesConvidados;
  onPermissoes: (p: PermissoesConvidados) => void;
  renderContactAction?: ContactActionRender;
  autoFocus?: boolean;
}

export function GuestEditor({ hooks, organizer, value, onChange, permissoes, onPermissoes, renderContactAction, autoFocus }: GuestEditorProps) {
  const [q, setQ] = React.useState('');
  const [active, setActive] = React.useState(0);
  const [permOpen, setPermOpen] = React.useState(false);
  const contatos = hooks.useContatos(q);
  const listId = React.useId();
  const taken = new Set(value.map((g) => g.email.toLowerCase()));
  const options: Contato[] = [
    ...(contatos.data ?? []).filter((c) => !taken.has(c.email.toLowerCase())),
    ...(EMAIL_RE.test(q.trim()) && !taken.has(q.trim().toLowerCase()) && !(contatos.data ?? []).some((c) => c.email.toLowerCase() === q.trim().toLowerCase())
      ? [{ id: `email:${q.trim()}`, nome: '', email: q.trim() }]
      : []),
  ];
  const phones = React.useRef(new Map<string, string | null | undefined>());

  const add = (c: Contato) => {
    phones.current.set(c.email.toLowerCase(), c.telefone);
    const guests = value.length === 0 && organizer ? [{ email: organizer.email, nome: organizer.nome, resposta: 'sim' as const, organizador: true }] : [];
    onChange([...value, ...guests, { email: c.email, nome: c.nome || null, resposta: 'pendente' }]);
    setQ('');
    setActive(0);
  };
  const remove = (email: string) => {
    const next = value.filter((g) => g.email !== email);
    onChange(next.every((g) => g.organizador) ? [] : next);
  };

  const others = value.filter((g) => !g.organizador);
  return (
    <div className="space-y-2" data-testid="agenda-guests">
      <div className="relative">
        <input
          autoFocus={autoFocus}
          role="combobox"
          aria-expanded={options.length > 0}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={options[active] ? `${listId}-${active}` : undefined}
          aria-label="Adicionar convidados"
          placeholder="Adicionar convidados"
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setActive(0);
          }}
          onKeyDown={(e) => {
            if (e.key === 'ArrowDown') {
              e.preventDefault();
              setActive((a) => Math.min(options.length - 1, a + 1));
            } else if (e.key === 'ArrowUp') {
              e.preventDefault();
              setActive((a) => Math.max(0, a - 1));
            } else if (e.key === 'Enter' && options[active]) {
              e.preventDefault();
              add(options[active]);
            }
          }}
          className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
        />
        {options.length > 0 && (
          <ul id={listId} role="listbox" className="absolute inset-x-0 top-11 z-50 max-h-64 overflow-y-auto rounded-md border border-border bg-popover py-1 shadow-lg">
            {options.map((c, i) => (
              <li
                key={c.id}
                id={`${listId}-${i}`}
                role="option"
                aria-selected={i === active}
                onMouseDown={(e) => {
                  e.preventDefault();
                  add(c);
                }}
                className={cn('flex cursor-pointer items-center gap-3 px-3 py-2 text-sm', i === active && 'bg-accent')}
              >
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-medium uppercase">{(c.nome || c.email).slice(0, 1)}</span>
                <span className="min-w-0">
                  {c.nome && <span className="block truncate">{c.nome}</span>}
                  <span className="block truncate text-muted-foreground">{c.email}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
      {others.length > 0 && (
        <>
          <ul className="space-y-0.5">
            {value.map((g) => (
              <li key={g.email} className="group flex items-center gap-2 rounded-md px-1 py-1 text-sm hover:bg-accent/60">
                <span className="relative flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-medium uppercase">
                  {(g.nome || g.email).slice(0, 1)}
                  {g.resposta === 'sim' && <CheckCircle2 className="absolute -bottom-0.5 -right-0.5 h-3.5 w-3.5 rounded-full bg-card text-success" aria-label="Aceito" />}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate">
                    {g.nome || g.email}
                    {g.sem_disponibilidade && <span aria-label="disponibilidade indisponível">*</span>}
                  </span>
                  {g.organizador ? <span className="block text-xs text-muted-foreground">Organizador</span> : g.opcional ? <span className="block text-xs text-muted-foreground">Opcional</span> : null}
                </span>
                {/* Contact action slot (e.g. the WhatsApp chat button). */}
                <span className="flex h-8 w-8 shrink-0 items-center justify-center" data-testid="agenda-guest-contact-slot">
                  {renderContactAction?.({ email: g.email, nome: g.nome, telefone: phones.current.get(g.email.toLowerCase()) })}
                </span>
                {!g.organizador && (
                  <>
                    <button
                      type="button"
                      onClick={() => onChange(value.map((x) => (x.email === g.email ? { ...x, opcional: !x.opcional } : x)))}
                      className="hidden rounded px-1.5 text-xs text-muted-foreground hover:bg-accent group-hover:inline group-focus-within:inline"
                    >
                      {g.opcional ? 'Obrigatório' : 'Opcional'}
                    </button>
                    <button type="button" aria-label={`Remover ${g.nome || g.email}`} onClick={() => remove(g.email)} className="rounded-full p-1 text-muted-foreground hover:bg-accent">
                      <X className="h-4 w-4" />
                    </button>
                  </>
                )}
              </li>
            ))}
          </ul>
          {value.some((g) => g.sem_disponibilidade) && <p className="text-xs text-muted-foreground">* Não é possível mostrar a disponibilidade deste convidado.</p>}
        </>
      )}
      <PermissionsBox value={permissoes} onChange={onPermissoes} open={permOpen} onToggle={() => setPermOpen((o) => !o)} />
    </div>
  );
}

export function PermissionsBox({ value, onChange, open, onToggle }: { value: PermissoesConvidados; onChange: (v: PermissoesConvidados) => void; open: boolean; onToggle: () => void }) {
  const summary = [value.modificar && 'Modificar evento', value.convidar && 'Convidar outras pessoas', value.ver_lista && 'Ver lista de convidados'].filter(Boolean).join(' · ') || 'Nenhuma';
  const row = (key: keyof PermissoesConvidados, label: string) => (
    <label className="flex items-center gap-2 py-1 text-sm">
      <input type="checkbox" className="h-4 w-4 accent-[hsl(var(--primary))]" checked={value[key]} onChange={(e) => onChange({ ...value, [key]: e.target.checked })} />
      {label}
    </label>
  );
  return (
    <div className="rounded-md">
      <button type="button" aria-expanded={open} onClick={onToggle} className="flex w-full items-center justify-between rounded-md px-1 py-1 text-left text-sm hover:bg-accent/60">
        <span>
          <span className="block font-medium">Permissões de convidados</span>
          <span className="block text-xs text-muted-foreground">{summary}</span>
        </span>
        <ChevronDown className={cn('h-4 w-4 transition-transform', open && 'rotate-180')} />
      </button>
      {open && (
        <div className="px-1 pt-1">
          {row('modificar', 'Modificar evento')}
          {row('convidar', 'Convidar outras pessoas')}
          {row('ver_lista', 'Ver lista de convidados')}
        </div>
      )}
    </div>
  );
}

export type GuestPrompt = 'convite' | 'atualizacao' | 'cancelamento';

const PROMPT_TITLE: Record<GuestPrompt, string> = {
  convite: 'Enviar e-mails de convite para os convidados?',
  atualizacao: 'Enviar e-mails de atualização para os convidados atuais?',
  cancelamento: 'Enviar e-mails de cancelamento?',
};

/** The answer: send / don't send, or back (Voltar para a edição / Cancelar = nothing is written). */
export function GuestNotifyDialog({ kind, onAnswer }: { kind: GuestPrompt | null; onAnswer: (a: EnvioConvidados | 'voltar', mensagem?: string) => void }) {
  const [msg, setMsg] = React.useState('');
  React.useEffect(() => setMsg(''), [kind]);
  if (!kind) return null;
  const back = kind === 'atualizacao' ? 'Cancelar' : 'Voltar para a edição';
  return (
    <Modal
      open
      onOpenChange={(o) => !o && onAnswer('voltar')}
      title={PROMPT_TITLE[kind]}
      testId="agenda-guest-dialog"
      footer={
        <>
          <TextButton onClick={() => onAnswer('voltar')}>{back}</TextButton>
          <TextButton onClick={() => onAnswer('nao_enviar')} testId="agenda-nao-enviar">
            Não enviar
          </TextButton>
          <TextButton primary onClick={() => onAnswer('enviar', msg.trim() || undefined)} testId="agenda-enviar">
            Enviar
          </TextButton>
        </>
      }
    >
      {kind !== 'convite' && (
        <textarea
          aria-label="Mensagem opcional para os convidados"
          placeholder="Mensagem opcional"
          value={msg}
          onChange={(e) => setMsg(e.target.value)}
          className="min-h-20 w-full rounded-md border border-input bg-background p-2 text-sm focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring"
        />
      )}
    </Modal>
  );
}
