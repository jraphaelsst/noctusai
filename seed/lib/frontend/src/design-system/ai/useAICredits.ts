/**
 * `useAICredits` — the org's AI-credit BALANCE for the header card (`<AICreditBadge/>`), plus the
 * gateways the top-up dialog may use. Backed by CORE through `coreApi`, so every product (Core,
 * Assistant, Social Wiring, ...) reads the same wallet.
 *
 * Who can read what: `GET /api/credits/balance` answers ANY member of the selected org with only the
 * balance in R$ and the alert state (ok / low / zero / blocked). `GET /api/credits/wallet` (gateways
 * for the top-up) answers owner / admin / manager only and is read lazily, when the dialog opens.
 * A refusal (403) or a missing surface (404/503) is the DESIGNED "nothing to show" answer and
 * resolves to `null`; any other failure throws so the badge can say the balance is unavailable
 * instead of going silent.
 *
 * A purchase invalidates the balance AND Core's own wallet key ("Créditos e uso" page), so a purchase
 * made there and one made from the header refresh each other.
 */
import { useQuery } from '@tanstack/react-query';
import { coreApi } from '@noctusai/seed/infra';

import type { ApiClient } from '../../api';

import { useCacheWriteMutation } from '../../cache-writes';

export type CreditGateway = 'asaas' | 'stripe';
export type CreditBillingMethod = 'pix' | 'boleto' | 'card';

export type AICreditState = 'ok' | 'low' | 'zero' | 'blocked';

/** What every member of the org may see (`GET /api/credits/balance`): never cost, margin or purchases. */
export interface AICreditBalance {
  exists: boolean;
  mode: 'prepaid' | 'postpaid_trusted' | 'byok' | null;
  balance_brl: number;
  state: AICreditState;
}

export interface AICreditPurchaseInput {
  amount_brl: string;
  gateway: CreditGateway;
  billing_method: CreditBillingMethod;
  tax_id?: string;
}

export interface AICreditPurchaseResult {
  purchase_id: string;
  credits: number;
  amount_cents: number;
  checkout_url: string | null;
  gateway: string;
  pix_qr: { payload: string; encoded_image: string; expiration_date?: string | null } | null;
}

export const aiCreditKeys = {
  balance: (orgId: string) => ['core-credits', orgId, 'balance'] as const,
  /** Own key: it stores only the gateway list, so it must not share Core's `wallet` entry (a different shape). */
  gateways: (orgId: string) => ['core-credits', orgId, 'gateways'] as const,
  /** Same key as Core's `creditKeys.wallet` — one cache entry per org, shared by header and page. */
  wallet: (orgId: string) => ['core-credits', orgId, 'wallet'] as const,
};

/** Statuses that mean "this org/user has no wallet card", not "something broke". */
const NO_CARD = ['[403]', '[404]', '[503]'];

function unwrap<T>(res: unknown): T {
  return (res && typeof res === 'object' && 'data' in res ? (res as { data: T }).data : res) as T;
}

/** The HTTP client the wallet is read through: a product on the shared session uses `coreApi`; Core itself passes its own `api`. */
export type AICreditsClient = Pick<ApiClient, 'get' | 'post'>;

export function useAICredits(orgId: string | null | undefined, enabled: boolean, client: AICreditsClient = coreApi) {
  return useQuery<AICreditBalance | null, Error>({
    queryKey: aiCreditKeys.balance(orgId ?? '_none'),
    queryFn: async () => {
      try {
        const body = unwrap<Partial<AICreditBalance> | null>(await client.get('/api/credits/balance'));
        if (!body || typeof body.balance_brl !== 'number') return null;
        return { exists: Boolean(body.exists), mode: body.mode ?? null, balance_brl: body.balance_brl, state: body.state ?? 'ok' };
      } catch (err) {
        if (err instanceof Error && NO_CARD.some((p) => err.message.startsWith(p))) return null;
        throw err;
      }
    },
    enabled: Boolean(orgId && enabled),
    // Coming back from the gateway's tab is how the new balance shows up.
    refetchOnWindowFocus: true,
    // poll-budget: no interval; one read per mount/focus, staleTime-guarded
    staleTime: 30_000,
    retry: 1,
  });
}

/** The gateways a top-up may use — owner/admin/manager only (the wallet read), fetched when the dialog opens. */
export function useAICreditGateways(orgId: string | null | undefined, enabled: boolean, client: AICreditsClient = coreApi) {
  return useQuery<CreditGateway[], Error>({
    queryKey: aiCreditKeys.gateways(orgId ?? '_none'),
    queryFn: async () => {
      try {
        const body = unwrap<{ gateways?: CreditGateway[] } | null>(await client.get('/api/credits/wallet'));
        return body?.gateways ?? [];
      } catch (err) {
        if (err instanceof Error && NO_CARD.some((p) => err.message.startsWith(p))) return [];
        throw err;
      }
    },
    enabled: Boolean(orgId && enabled),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useAICreditPurchase(orgId: string | null | undefined, client: AICreditsClient = coreApi) {
  return useCacheWriteMutation<AICreditPurchaseResult, AICreditPurchaseInput>({
    mutationFn: async (body) =>
      unwrap<AICreditPurchaseResult>(await client.post('/api/credits/purchase', body)),
    // Nothing is credited until the gateway's paid webhook: the balance cannot be written here,
    // so the wallet is settled by the background refetch (and again when the tab regains focus).
    targets: [],
    invalidate: [aiCreditKeys.balance(orgId ?? '_none'), aiCreditKeys.wallet(orgId ?? '_none')],
  });
}
