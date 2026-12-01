/**
 * Admin > Notificações — every owner-facing notification the products send (the WhatsApp scripted messages behind
 * "me avise"), grouped by product, each with its on/off switch, its AUDIENCE and how it behaved in the last 30 days.
 *
 * "Quem recebe os avisos" (owner, 2026-11-30) is the ONE shared recipient list for both audiences: per person, a
 * name, WhatsApp and e-mail, and channel switches per audience — client notices (WhatsApp / e-mail) and NoctusAI's
 * own notices (e-mail only: never WhatsApp, not even to the owner).
 *
 * Purpose (owner, 2026-11-09): validate created notifications day to day and stop receiving a type without a deploy.
 * Products DECLARE their kinds in code and register them on their own (seed `notification_catalog`), so this page
 * lists what exists — nothing is typed in here. Products cache the switch for up to 60 s; the page says so.
 */
import { useId, useState, type FormEvent } from 'react';
import { QueryErrorState, useConfirm } from '@noctusai/lib/components';
import { Badge, Button, EmptyState, Input, Skeleton, Switch } from '@noctusai/lib/design-system';
import {
  type NotificationKindRow,
  type NotificationProduct,
  type SendStatus,
  useNotificationCatalog,
  useNotificationSends,
  useSwitchNotification,
} from '../../lib/notificationCatalog';
import {
  type AddFormErrors,
  type CanalCliente,
  type OwnerRecipient,
  defaultChannels,
  effectiveChannels,
  isValidEmail,
  serverAddError,
  useAddOwnerRecipient,
  useOwnerLineStatus,
  useOwnerRecipients,
  usePatchOwnerRecipient,
  useRemoveOwnerRecipient,
  useSetKindChannels,
  validateAddRecipient,
} from '../../lib/ownerLine';

const STATUS_LABEL: Record<SendStatus, string> = {
  sent: 'enviada',
  partial: 'parcial',
  failed: 'falhou',
  suppressed: 'desligada',
  no_recipient: 'sem destinatário',
};

const CHANNEL_LABEL: Record<string, string> = { whatsapp: 'WhatsApp', email: 'e-mail', in_app: 'sino' };

export const AUDIENCE_LABEL: Record<'cliente' | 'interno', string> = {
  cliente: 'Aviso do cliente',
  interno: 'Aviso interno NoctusAI',
};

function formatWhen(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
}

function StatusBadge({ status }: { status: SendStatus | undefined }) {
  if (!status) return <Badge variant="outline">nunca disparou</Badge>;
  const variant = status === 'sent' ? 'default' : status === 'failed' || status === 'no_recipient' ? 'destructive' : 'muted';
  return <Badge variant={variant}>{STATUS_LABEL[status]}</Badge>;
}

function SendHistory({ product, kind }: { product: string; kind: string }) {
  const sends = useNotificationSends(product, kind, true);
  if (sends.isPending && !sends.data) return <Skeleton className="h-16 w-full" />;
  if (sends.isError && !sends.data) return <QueryErrorState query={sends} variant="inline" />;
  const rows = sends.data ?? [];
  if (rows.length === 0) return <p className="text-xs text-muted-foreground">Nenhum disparo registrado ainda.</p>;
  return (
    <ul className="space-y-1 text-xs">
      {rows.map((r) => (
        <li key={r.id} className="flex flex-wrap items-center gap-2">
          <span className="w-24 shrink-0 text-muted-foreground">{formatWhen(r.created_at)}</span>
          <StatusBadge status={r.status} />
          <span className="text-muted-foreground">
            {r.delivered}/{r.recipients} entregue(s)
          </span>
          {r.reason && <span className="min-w-0 break-words text-muted-foreground">· {r.reason}</span>}
        </li>
      ))}
    </ul>
  );
}

/** Per-kind toggles: who on the shared list receives THIS kind, by which channel (recipient × kind × channel). */
function KindRecipients({ row }: { row: NotificationKindRow }) {
  const recipients = useOwnerRecipients();
  const set = useSetKindChannels();
  const audiencia = row.audiencia ?? 'cliente';
  const items = recipients.data?.items ?? [];
  if (recipients.isPending && !recipients.data) return <Skeleton className="h-10 w-full" />;
  if (recipients.isError && !recipients.data) return <QueryErrorState query={recipients} />;
  if (!row.audiencia) {
    return (
      <p className="text-xs text-muted-foreground">
        Este aviso ainda não informou se é do cliente ou interno; os canais por pessoa aparecem após o próximo deploy
        do produto.
      </p>
    );
  }
  if (items.length === 0) {
    return <p className="text-xs text-muted-foreground">Ninguém na lista de destinatários. Adicione uma pessoa acima.</p>;
  }
  const canais: CanalCliente[] = audiencia === 'interno' ? ['email'] : ['whatsapp', 'email'];
  return (
    <div className="space-y-2">
      <p className="text-xs text-muted-foreground">
        {audiencia === 'interno'
          ? 'Aviso interno: só por e-mail, do remetente noreply da NoctusAI — nunca por WhatsApp.'
          : 'Aviso do cliente: por WhatsApp e/ou e-mail. Sem escolha aqui, vale o padrão da pessoa na lista acima.'}
      </p>
      <ul className="space-y-2">
        {items.map((r) => {
          const who = r.nome || (r.numero ? displayNumero(r.numero) : r.email ?? 'destinatário');
          const eff = effectiveChannels(r, audiencia, row.product, row.kind);
          return (
            <li key={r.id} className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <span className="min-w-32 text-sm text-foreground">{who}</span>
              {canais.map((canal) => {
                const semEndereco = canal === 'whatsapp' ? !r.numero : !r.email;
                return (
                  <ChannelSwitch
                    key={canal}
                    label={`${CHANNEL_LABEL[canal]} de ${who} para "${row.titulo}"`}
                    text={CHANNEL_LABEL[canal]}
                    checked={eff.canais.includes(canal) && !semEndereco}
                    disabled={set.isPending || !r.ativo || semEndereco}
                    hint={semEndereco ? (canal === 'whatsapp' ? 'Sem WhatsApp cadastrado.' : 'Sem e-mail cadastrado.') : undefined}
                    onChange={(on) =>
                      set.mutate({ id: r.id, product: row.product, kind: row.kind, canais: toggled(eff.canais, canal, on) })
                    }
                  />
                );
              })}
              {!r.ativo && <span className="text-xs text-muted-foreground">pausado</span>}
              {eff.personalizado && (
                <Button
                  variant="ghost"
                  size="sm"
                  disabled={set.isPending}
                  onClick={() => set.mutate({ id: r.id, product: row.product, kind: row.kind, canais: null })}
                >
                  Usar padrão
                </Button>
              )}
            </li>
          );
        })}
      </ul>
      {set.isError && (
        <p role="alert" className="text-xs text-destructive">
          Não foi possível salvar: {set.error.message}. O interruptor voltou ao estado anterior.
        </p>
      )}
    </div>
  );
}

function KindRow({ row }: { row: NotificationKindRow }) {
  const [open, setOpen] = useState(false);
  const [who, setWho] = useState(false);
  const toggle = useSwitchNotification();
  const c = row.counts_30d;
  const problems = c.failed + c.no_recipient;
  const label = `${row.enabled ? 'Desligar' : 'Ligar'} "${row.titulo}"`;
  return (
    <li className="rounded-lg border border-border bg-card p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-sm font-semibold text-foreground">{row.titulo}</h3>
            <code className="text-xs text-muted-foreground">{row.kind}</code>
            {row.audiencia && (
              <Badge variant={row.audiencia === 'interno' ? 'muted' : 'default'}>{AUDIENCE_LABEL[row.audiencia]}</Badge>
            )}
            {row.canais.map((ch) => (
              <Badge key={ch} variant="outline">{CHANNEL_LABEL[ch] ?? ch}</Badge>
            ))}
          </div>
          <p className="text-sm text-muted-foreground">{row.descricao}</p>
          <p className="text-xs text-muted-foreground">
            <span className="font-medium text-foreground">Quando dispara:</span> {row.gatilho}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">{row.enabled ? 'Ligada' : 'Desligada'}</span>
          <Switch
            checked={row.enabled}
            disabled={toggle.isPending}
            aria-label={label}
            onCheckedChange={(enabled) => toggle.mutate({ product: row.product, kind: row.kind, enabled })}
          />
        </div>
      </div>
      {toggle.isError && (
        <p role="alert" className="mt-2 text-xs text-destructive">
          Não foi possível salvar: {toggle.error.message}. O interruptor voltou ao estado anterior.
        </p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-muted-foreground">
        <span className="flex items-center gap-2">
          Último disparo: <StatusBadge status={row.last_dispatch?.status} /> {formatWhen(row.last_dispatch?.at)}
        </span>
        <span>Última entrega: {formatWhen(row.last_sent_at)}</span>
        <span>
          30 dias: {c.sent + c.partial} enviada(s)
          {c.suppressed > 0 && ` · ${c.suppressed} desligada(s)`}
          {problems > 0 && <span className="text-destructive"> · {problems} com problema</span>}
        </span>
        <Button variant="ghost" size="sm" onClick={() => setWho((v) => !v)} aria-expanded={who}>
          {who ? 'Ocultar quem recebe' : 'Quem recebe'}
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
          {open ? 'Ocultar histórico' : 'Histórico'}
        </Button>
      </div>
      {who && (
        <div className="mt-3 rounded-md bg-muted/30 p-3">
          <KindRecipients row={row} />
        </div>
      )}
      {open && (
        <div className="mt-3 rounded-md bg-muted/30 p-3">
          <SendHistory product={row.product} kind={row.kind} />
        </div>
      )}
    </li>
  );
}

function ProductSection({ group }: { group: NotificationProduct }) {
  const toggle = useSwitchNotification();
  const empty = group.total === 0;
  const allOn = empty || group.enabled_count === group.total;
  const allOff = empty || group.enabled_count === 0;
  return (
    <section className="space-y-3" aria-labelledby={`notif-${group.product}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id={`notif-${group.product}`} className="text-lg font-semibold text-foreground">
          {group.product}{' '}
          <span className="text-sm font-normal text-muted-foreground">
            {group.enabled_count} de {group.total} ligada(s)
          </span>
        </h2>
        <div className="flex gap-2">
          <Button
            variant="outline" size="sm" disabled={allOn || toggle.isPending}
            onClick={() => toggle.mutate({ product: group.product, kind: null, enabled: true })}
          >
            Ligar todas
          </Button>
          <Button
            variant="outline" size="sm" disabled={allOff || toggle.isPending}
            onClick={() => toggle.mutate({ product: group.product, kind: null, enabled: false })}
          >
            Desligar todas
          </Button>
        </div>
      </div>
      {toggle.isError && (
        <p role="alert" className="text-xs text-destructive">Não foi possível salvar: {toggle.error.message}.</p>
      )}
      {empty ? (
        <p className="text-sm text-muted-foreground">
          Este produto está no ar, mas não declara nenhum aviso para o dono — nada dele chega por WhatsApp.
        </p>
      ) : (
        <ul className="space-y-3">
          {group.kinds.map((k) => (
            <KindRow key={k.kind} row={k} />
          ))}
        </ul>
      )}
    </section>
  );
}

/** "+5511999999999" -> "+55 11 99999-9999" (BR mobile/landline); anything else is shown as stored. */
// NOC-REMEDIATE[br-phone-display]: 2nd hand-rolled BR display formatter (1st: social-wiring useJuliaEquipeWhatsapp.ts). The 3rd moves both into seed phone.ts as formatPhoneDisplay.
export function displayNumero(e164: string): string {
  const m = /^\+55(\d{2})(\d{4,5})(\d{4})$/.exec(e164);
  return m ? `+55 ${m[1]} ${m[2]}-${m[3]}` : e164;
}

function LineStatus() {
  const line = useOwnerLineStatus();
  if (line.isPending && !line.data) return <Skeleton className="h-5 w-72" />;
  if (line.isError && !line.data) return <QueryErrorState query={line} variant="inline" />;
  const d = line.data;
  if (!d) return null;
  return d.configurada ? (
    <p role="status" className="text-sm text-foreground">
      Linha NoctusAI: conectada{d.instancia ? ` (${d.instancia})` : ''}
    </p>
  ) : (
    <p role="status" className="text-sm text-destructive">
      Linha NoctusAI: não configurada — os avisos por WhatsApp ficam registrados como falha até a linha ser conectada.
    </p>
  );
}

function toggled<T extends string>(list: T[], canal: T, on: boolean): T[] {
  return on ? (list.includes(canal) ? list : [...list, canal]) : list.filter((c) => c !== canal);
}

function ChannelSwitch({ label, text, checked, disabled, hint, onChange }: {
  label: string; text: string; checked: boolean; disabled: boolean; hint?: string; onChange: (on: boolean) => void;
}) {
  return (
    <span className="flex items-center gap-2" title={hint}>
      <Switch checked={checked} disabled={disabled} aria-label={label} onCheckedChange={onChange} />
      <span className="text-xs text-foreground">{text}</span>
    </span>
  );
}

function EmailEditor({ row }: { row: OwnerRecipient }) {
  const patch = usePatchOwnerRecipient();
  const uid = useId();
  const [value, setValue] = useState(row.email ?? '');
  const [error, setError] = useState<string | null>(null);
  const dirty = value.trim().toLowerCase() !== (row.email ?? '');
  function onSave(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (value.trim() && !isValidEmail(value)) {
      setError('E-mail inválido. Ex.: nome@empresa.com.br');
      return;
    }
    patch.mutate(
      { id: row.id, email: value.trim() || null },
      { onError: (err) => setError(serverAddError(err)?.email ?? `Não foi possível salvar: ${err.message}.`) },
    );
  }
  return (
    <form onSubmit={onSave} noValidate className="flex flex-wrap items-center gap-2" aria-label={`E-mail de ${row.nome || 'destinatário'}`}>
      <label htmlFor={`${uid}-email`} className="text-xs text-muted-foreground">E-mail</label>
      <Input
        id={`${uid}-email`} type="email" autoComplete="off" placeholder="nome@empresa.com.br" className="h-8 w-64"
        value={value} onChange={(e) => setValue(e.target.value)} aria-invalid={!!error}
      />
      <Button type="submit" variant="outline" size="sm" disabled={!dirty || patch.isPending}>Salvar e-mail</Button>
      {error && <p role="alert" className="w-full text-xs text-destructive">{error}</p>}
    </form>
  );
}

function RecipientRow({ row }: { row: OwnerRecipient }) {
  const patch = usePatchOwnerRecipient();
  const remove = useRemoveOwnerRecipient();
  const confirm = useConfirm();
  const label = row.numero ? displayNumero(row.numero) : row.email ?? '';
  const who = row.nome || label;
  const semNumero = 'Cadastre um WhatsApp para ligar este canal (remova e adicione de novo com o número).';
  const semEmail = 'Informe um e-mail acima para ligar este canal.';
  const setCliente = (canal: CanalCliente, on: boolean) =>
    patch.mutate({ id: row.id, canais_cliente: toggled(row.canais_cliente, canal, on) });
  async function onRemove() {
    const ok = await confirm({
      title: 'Remover destinatário?',
      description: `${row.nome ? `${row.nome} (${label})` : label} deixa de receber todos os avisos.`,
      confirmLabel: 'Remover',
      tone: 'danger',
    });
    if (ok) remove.mutate({ id: row.id });
  }
  return (
    <li className="rounded-lg border border-border bg-card p-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-foreground">{row.nome || 'Sem nome'}</p>
          <p className="text-xs text-muted-foreground">
            <span>{row.numero ? displayNumero(row.numero) : 'sem WhatsApp'}</span>
            <span aria-hidden="true"> · </span>
            <span>{row.email ?? 'sem e-mail'}</span>
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-muted-foreground">{row.ativo ? 'Recebendo' : 'Pausado'}</span>
          <Switch
            checked={row.ativo}
            disabled={patch.isPending}
            aria-label={`${row.ativo ? 'Pausar' : 'Ativar'} avisos para ${who}`}
            onCheckedChange={(ativo) => patch.mutate({ id: row.id, ativo })}
          />
          <Button
            variant="outline" size="sm" disabled={remove.isPending}
            aria-label={`Remover ${who}`}
            onClick={onRemove}
          >
            Remover
          </Button>
        </div>
      </div>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <fieldset className="space-y-2 rounded-md border border-border p-2">
          <legend className="px-1 text-xs font-medium text-foreground">{AUDIENCE_LABEL.cliente}s (ex.: leads da One)</legend>
          <div className="flex flex-wrap gap-4">
            <ChannelSwitch
              label={`${who} — avisos do cliente: WhatsApp`} text="WhatsApp" checked={row.canais_cliente.includes('whatsapp')}
              disabled={patch.isPending || !row.numero} hint={row.numero ? undefined : semNumero}
              onChange={(on) => setCliente('whatsapp', on)}
            />
            <ChannelSwitch
              label={`${who} — avisos do cliente: E-mail`} text="E-mail" checked={row.canais_cliente.includes('email')}
              disabled={patch.isPending || !row.email} hint={row.email ? undefined : semEmail}
              onChange={(on) => setCliente('email', on)}
            />
          </div>
        </fieldset>
        <fieldset className="space-y-2 rounded-md border border-border p-2">
          <legend className="px-1 text-xs font-medium text-foreground">{AUDIENCE_LABEL.interno}s</legend>
          <div className="flex flex-wrap items-center gap-4">
            <ChannelSwitch
              label={`${who} — avisos internos NoctusAI: E-mail`} text="E-mail" checked={row.canais_interno.includes('email')}
              disabled={patch.isPending || !row.email} hint={row.email ? undefined : semEmail}
              onChange={(on) => patch.mutate({ id: row.id, canais_interno: on ? ['email'] : [] })}
            />
            <span className="text-xs text-muted-foreground">Nunca por WhatsApp.</span>
          </div>
        </fieldset>
      </div>
      <div className="mt-2">
        <EmailEditor row={row} />
      </div>
      {patch.isError && (
        <p role="alert" className="mt-2 text-xs text-destructive">
          Não foi possível salvar: {patch.error.message}. O interruptor voltou ao estado anterior.
        </p>
      )}
      {remove.isError && (
        <p role="alert" className="mt-2 text-xs text-destructive">
          Não foi possível remover: {remove.error.message}. Tente de novo.
        </p>
      )}
    </li>
  );
}

function AddRecipientForm() {
  const add = useAddOwnerRecipient();
  const uid = useId();
  const [numero, setNumero] = useState('');
  const [nome, setNome] = useState('');
  const [email, setEmail] = useState('');
  const [errors, setErrors] = useState<AddFormErrors>({});
  const [general, setGeneral] = useState<string | null>(null);

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    setGeneral(null);
    const found = validateAddRecipient(numero, nome, email);
    setErrors(found);
    if (found.numero || found.nome || found.email) return;
    add.mutate(
      {
        ...(numero.trim() ? { numero: numero.trim() } : {}),
        ...(email.trim() ? { email: email.trim() } : {}),
        ...(nome.trim() ? { nome: nome.trim() } : {}),
        ...defaultChannels(numero, email),
      },
      {
        onSuccess: () => {
          setNumero('');
          setNome('');
          setEmail('');
          setErrors({});
        },
        onError: (err) => {
          const field = serverAddError(err);
          if (field) setErrors(field);
          else setGeneral(`Não foi possível adicionar: ${err.message}. Tente de novo.`);
        },
      },
    );
  }

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-wrap items-start gap-3" aria-label="Adicionar destinatário">
      <div className="space-y-1">
        <label htmlFor={`${uid}-numero`} className="text-xs font-medium text-foreground">Número (WhatsApp)</label>
        <Input
          id={`${uid}-numero`} inputMode="tel" autoComplete="off" placeholder="(11) 99999-9999"
          value={numero} onChange={(e) => setNumero(e.target.value)}
          aria-invalid={!!errors.numero} aria-describedby={errors.numero ? `${uid}-numero-err` : undefined}
        />
        {errors.numero && <p id={`${uid}-numero-err`} role="alert" className="text-xs text-destructive">{errors.numero}</p>}
      </div>
      <div className="space-y-1">
        <label htmlFor={`${uid}-email`} className="text-xs font-medium text-foreground">E-mail (opcional)</label>
        <Input
          id={`${uid}-email`} type="email" autoComplete="off" placeholder="nome@empresa.com.br"
          value={email} onChange={(e) => setEmail(e.target.value)}
          aria-invalid={!!errors.email} aria-describedby={errors.email ? `${uid}-email-err` : undefined}
        />
        {errors.email && <p id={`${uid}-email-err`} role="alert" className="text-xs text-destructive">{errors.email}</p>}
      </div>
      <div className="space-y-1">
        <label htmlFor={`${uid}-nome`} className="text-xs font-medium text-foreground">Nome (opcional)</label>
        <Input
          id={`${uid}-nome`} autoComplete="off" placeholder="Ex.: Raphael"
          value={nome} onChange={(e) => setNome(e.target.value)}
          aria-invalid={!!errors.nome} aria-describedby={errors.nome ? `${uid}-nome-err` : undefined}
        />
        {errors.nome && <p id={`${uid}-nome-err`} role="alert" className="text-xs text-destructive">{errors.nome}</p>}
      </div>
      <div className="pt-5">
        <Button type="submit" disabled={add.isPending}>{add.isPending ? 'Adicionando…' : 'Adicionar'}</Button>
      </div>
      {general && <p role="alert" className="w-full text-xs text-destructive">{general}</p>}
    </form>
  );
}

function OwnerRecipientsSection() {
  const query = useOwnerRecipients();
  const { data, isPending, isFetching } = query;
  const items = data?.items ?? [];
  return (
    <section className="space-y-3" aria-labelledby="notif-destinatarios">
      <div>
        <h2 id="notif-destinatarios" className="text-lg font-semibold text-foreground">Quem recebe os avisos</h2>
        <p className="max-w-prose text-sm text-muted-foreground">
          Uma única lista para todos os avisos. Para cada pessoa, escolha os canais de cada tipo de aviso: os avisos
          do cliente (por exemplo, leads e vídeos da One) por WhatsApp e/ou e-mail; os avisos internos da NoctusAI
          só por e-mail, do remetente noreply da plataforma — nunca por WhatsApp. Ao adicionar, a pessoa começa com
          os avisos do cliente no WhatsApp (se tiver número) e os internos no e-mail (se tiver e-mail). Os produtos
          (por exemplo, o número de passagem para uma pessoa nos agentes) leem daqui.
        </p>
      </div>
      <LineStatus />
      {isPending && !data ? (
        <div className="space-y-2">
          {[0, 1].map((i) => <Skeleton key={i} className="h-14 w-full" />)}
        </div>
      ) : query.isError && !data ? (
        <QueryErrorState query={query} />
      ) : items.length === 0 ? (
        <EmptyState message="Ninguém cadastrado para receber os avisos. Adicione uma pessoa abaixo — sem destinatário, os avisos não são enviados." />
      ) : (
        <ul className="space-y-2" aria-busy={isFetching && !!data}>
          {items.map((r) => <RecipientRow key={r.id} row={r} />)}
        </ul>
      )}
      <AddRecipientForm />
    </section>
  );
}

export function AdminNotificacoes() {
  const query = useNotificationCatalog();
  const { data, isPending, isFetching } = query;
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Notificações</h1>
        <p className="max-w-prose text-sm text-muted-foreground">
          Todos os avisos que os produtos mandam para você (WhatsApp e e-mail), com o que dispara cada um e como se
          comportaram nos últimos 30 dias. Desligue um tipo para parar de recebê-lo — vale em até 1 minuto.
        </p>
      </div>
      <OwnerRecipientsSection />
      {isPending && !data ? (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
      ) : query.isError && !data ? (
        <QueryErrorState query={query} />
      ) : !data || data.products.length === 0 ? (
        <EmptyState message="Nenhuma notificação registrada ainda. Os produtos registram seus avisos sozinhos no primeiro disparo depois do deploy." />
      ) : (
        <div className="space-y-8" aria-busy={isFetching && !!data}>
          {data.sends_truncated && (
            <p role="status" className="text-xs text-muted-foreground">
              Muitos disparos no período: as contagens consideram os 20.000 mais recentes.
            </p>
          )}
          {data.products.map((g) => (
            <ProductSection key={g.product} group={g} />
          ))}
        </div>
      )}
    </div>
  );
}
