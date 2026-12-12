/**
 * `<AICreditBadge/>` — the header card with the org's AI credit left ("R$ 37,20 de IA"). Every
 * member of the org sees the balance; only owner/admin/manager get the "Recarregar" action.
 * Default-mounted by the seed layout via `DEFAULT_AI_BADGES`, so Core, Assistant, Social Wiring and
 * every product on the seed shell get it with no per-product code.
 *
 * Render rules:
 *   - no wallet / BYOK org / a refusal or missing surface → nothing (no zeros, no error);
 *   - loading → a skeleton the size of the card (never an early "R$ 0,00");
 *   - failed read (not a designed refusal) → a quiet "Saldo de IA indisponível";
 *   - 80% of the alert base used → amber; zero or blocked → red: managers read "IA pausada —
 *     recarregar", members "IA pausada — fale com o administrador".
 * Reads `GET /api/credits/balance` (balance + alert state only); provider cost, margin and
 * purchases never appear.
 */
import { useContext, useState } from 'react';
import { QueryClientContext } from '@tanstack/react-query';
import { Coins } from 'lucide-react';

import { MANAGE_TEAM_ROLES } from '../../roles';
import { useEffectiveSSOContext } from '../../use-effective-sso-context';
import { Skeleton } from '../ui/Skeleton';

import { AICreditTopUpDialog } from './AICreditTopUpDialog';
import { useAICreditGateways, useAICredits, type AICreditsClient } from './useAICredits';

const brl = (v: number) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(v);

export interface AICreditBadgeProps {
  className?: string;
  /**
   * Overrides for a host that is NOT on the shared product session (Core, which keeps its own
   * session): its own API client, the org id, and whether the viewer may top up the org's wallet.
   * Omitted → the seed shell's defaults (`coreApi` + the effective SSO org/role).
   */
  client?: AICreditsClient;
  orgId?: string | null;
  /** May top up (owner / admin / manager). Everyone else sees the balance only. */
  canManage?: boolean;
}

/** Outside a QueryClientProvider (isolated page tests, a shell without one) there is no wallet to read: render nothing. */
export function AICreditBadge(props: AICreditBadgeProps) {
  const qc = useContext(QueryClientContext);
  return qc ? <AICreditBadgeInner {...props} /> : null;
}

function AICreditBadgeInner({ className = '', client, orgId: orgIdProp, canManage: canManageProp }: AICreditBadgeProps) {
  const ctx = useEffectiveSSOContext();
  const orgId = orgIdProp !== undefined ? orgIdProp : ctx.orgId;
  const canManage = canManageProp ?? Boolean(ctx.isProductAdmin || MANAGE_TEAM_ROLES.includes(ctx.org.role as never));
  const { data, isPending, isError, isFetching } = useAICredits(orgId, true, client);
  const [open, setOpen] = useState(false);
  const gateways = useAICreditGateways(orgId, canManage && open, client);

  if (!orgId) return null;
  if (isPending && isFetching) return <Skeleton width={112} height={32} label="Carregando saldo de IA" />;
  if (isError) {
    return <span className={`text-xs text-muted-foreground ${className}`} role="status">Saldo de IA indisponível</span>;
  }
  if (!data || !data.exists || data.mode === 'byok') return null;

  const paused = data.state === 'zero' || data.state === 'blocked';
  const low = data.state === 'low';
  const tone = paused
    ? 'border-destructive/40 bg-destructive/10 text-destructive'
    : low
      ? 'border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-400'
      : 'border-border bg-background text-foreground';
  const label = paused
    ? canManage ? 'IA pausada — recarregar' : 'IA pausada — fale com o administrador'
    : `${brl(data.balance_brl)} de IA`;

  return (
    <>
      <span className={`inline-flex h-8 items-center gap-1 rounded-md border pl-2 pr-1 text-xs font-medium ${tone} ${className}`} data-testid="ai-credit-card">
        <Coins className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>{label}</span>
        {canManage ? (
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="ml-1 rounded px-2 py-1 text-xs font-semibold underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-ring"
            aria-label="Recarregar crédito de IA"
          >
            Recarregar
          </button>
        ) : (
          <span className="pr-1" />
        )}
      </span>
      {canManage ? (
        <AICreditTopUpDialog
          open={open}
          onClose={() => setOpen(false)}
          orgId={orgId}
          gateways={gateways.data ?? []}
          gatewaysLoading={gateways.isPending}
          client={client}
        />
      ) : null}
    </>
  );
}

export default AICreditBadge;
