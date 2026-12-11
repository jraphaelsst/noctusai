import React, { useState } from 'react';

import {
  CANCELABLE_STATUSES,
  useBillingSubscriptions,
  useCancelSubscription,
  type ManagedSubscription,
} from '../../hooks/useBillingSubscription';
import { formatDate } from '../../lib/utils';

const GATEWAY_LABEL: Record<string, string> = { stripe: 'Cartão (Stripe)', asaas: 'Asaas', manual: 'Manual' };

/** What "cancel at the end of the period" actually does, per gateway — said before the click. */
function endOfPeriodHint(sub: ManagedSubscription): string {
  const until = sub.current_period_end ? formatDate(sub.current_period_end) : 'o fim do período';
  if (sub.gateway === 'asaas') {
    return `As cobranças param agora; você mantém o acesso até ${until}.`;
  }
  return `Você mantém o acesso até ${until} e não há nova cobrança.`;
}

function SubscriptionRow({ sub }: { sub: ManagedSubscription }) {
  const [open, setOpen] = useState(false);
  const [atPeriodEnd, setAtPeriodEnd] = useState(true);
  const cancel = useCancelSubscription();
  const canCancel = CANCELABLE_STATUSES.includes(sub.status) && !sub.cancel_at_period_end;

  function confirm() {
    cancel.mutate(
      { subscriptionId: sub.id, atPeriodEnd },
      { onSuccess: () => setOpen(false) },
    );
  }

  return (
    <li className="rounded-md border border-border bg-background p-4" data-testid={`subscription-${sub.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-foreground">{sub.plans?.nome ?? 'Assinatura'}</p>
          <p className="text-xs text-muted-foreground">
            {GATEWAY_LABEL[sub.gateway] ?? sub.gateway} · {sub.status}
          </p>
        </div>
        {sub.cancel_at_period_end ? (
          <span className="rounded-md bg-warning-light px-3 py-1 text-xs text-warning-foreground">
            Cancela em {formatDate(sub.current_period_end)}
          </span>
        ) : sub.status === 'canceled' ? (
          <span className="rounded-md bg-muted px-3 py-1 text-xs text-muted-foreground">Cancelada</span>
        ) : canCancel && !open ? (
          <button
            type="button"
            className="rounded-md border border-border bg-background px-4 py-2 text-sm text-destructive hover:bg-muted"
            onClick={() => setOpen(true)}
          >
            Cancelar assinatura
          </button>
        ) : null}
      </div>

      {open && canCancel && (
        <div className="mt-4 space-y-3 border-t border-border pt-4">
          <label className="flex items-start gap-2 text-sm text-foreground">
            <input type="radio" name={`when-${sub.id}`} checked={atPeriodEnd} onChange={() => setAtPeriodEnd(true)} />
            <span>
              No fim do período
              <span className="block text-xs text-muted-foreground">{endOfPeriodHint(sub)}</span>
            </span>
          </label>
          <label className="flex items-start gap-2 text-sm text-foreground">
            <input type="radio" name={`when-${sub.id}`} checked={!atPeriodEnd} onChange={() => setAtPeriodEnd(false)} />
            <span>
              Agora
              <span className="block text-xs text-muted-foreground">O acesso ao produto é removido imediatamente.</span>
            </span>
          </label>
          {cancel.isError && (
            <p role="alert" className="rounded-md bg-danger-light px-3 py-2 text-sm text-destructive">
              Não foi possível cancelar: {(cancel.error as Error)?.message || 'tente novamente em instantes.'}
            </p>
          )}
          <div className="flex gap-3">
            <button
              type="button"
              className="rounded-md bg-destructive px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
              onClick={confirm}
              disabled={cancel.isPending}
            >
              {cancel.isPending ? 'Cancelando...' : 'Confirmar cancelamento'}
            </button>
            <button
              type="button"
              className="rounded-md border border-border bg-background px-4 py-2 text-sm text-foreground hover:bg-muted"
              onClick={() => { cancel.reset(); setOpen(false); }}
              disabled={cancel.isPending}
            >
              Manter assinatura
            </button>
          </div>
        </div>
      )}
    </li>
  );
}

export function CancelSubscriptionCard() {
  const { data, isPending, isError, error, refetch } = useBillingSubscriptions();

  if (isPending && !data) {
    return <div className="mb-8 h-20 animate-pulse rounded-lg border border-border bg-muted/40" aria-label="Carregando assinaturas" />;
  }
  if (isError && !data) {
    return (
      <div role="alert" className="mb-8 rounded-lg border border-border bg-card p-4 text-sm text-destructive">
        Não foi possível carregar suas assinaturas: {(error as Error)?.message}{' '}
        <button type="button" className="underline" onClick={() => refetch()}>Tentar de novo</button>
      </div>
    );
  }
  const rows = (data?.subscriptions ?? []).filter(
    (s) => CANCELABLE_STATUSES.includes(s.status) || s.status === 'canceled',
  );
  if (rows.length === 0) return null;
  return (
    <div className="mb-8 rounded-lg border border-border bg-card p-6 shadow-xs">
      <h3 className="mb-4 text-lg font-semibold text-foreground">Assinaturas</h3>
      <ul className="space-y-3">
        {rows.map((s) => <SubscriptionRow key={s.id} sub={s} />)}
      </ul>
    </div>
  );
}
