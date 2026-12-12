/**
 * `useAICredits` — the org's AI-credit wallet for the header card (`<AICreditBadge/>`) and the
 * top-up dialog. Backed by CORE (`GET /api/credits/wallet`, `POST /api/credits/purchase`) through
 * `coreApi`, so every product (Core, Assistant, Social Wiring, ...) reads the same wallet.
 *
 * Who can read it: Core answers owner / admin / manager of the selected org (`require_org_admin_dep`).
 * The query is not even sent for other roles. A refusal (403) or a missing surface (404/503) is
 * the DESIGNED "nothing to show" answer and resolves to `null`; any other failure throws so the
 * badge can say the balance is unavailable instead of going silent.
 *
 * The wallet key is the one Core's own "Créditos e uso" page uses, so a purchase made there and one
 * made from the header refresh each other.
 */
import { useQuery } from '@tanstack/react-query';
import { coreApi } from '@noctusai/seed/infra';

import type { ApiClient } from '../../api';

import { useCacheWriteMutation } from '../../cache-writes';

export type CreditGateway = 'asaas' | 'stripe';
export type CreditBillingMethod = 'pix' | 'boleto' | 'card';

export interface AICreditWallet {
  exists: boolean;
  mode: 'prepaid' | 'postpaid_trusted' | 'byok' | null;
  balance_credits: number;
  balance_brl: number;
  /** Fraction of the alert base already consumed (0..1+). */
  consumed_pct: number;
  credit_unit_brl: number;
  blocked: boolean;
}

export interface AICreditsView {
  wallet: AICreditWallet;
  gateways: CreditGateway[];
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

export function useAICredits(orgId: string | null | undefined, canRead: boolean, client: AICreditsClient = coreApi) {
  return useQuery<AICreditsView | null, Error>({
    queryKey: aiCreditKeys.wallet(orgId ?? '_none'),
    queryFn: async () => {
      try {
        const body = unwrap<Partial<AICreditsView> | null>(await client.get('/api/credits/wallet'));
        if (!body || !body.wallet || typeof body.wallet.balance_brl !== 'number') return null;
        return { wallet: body.wallet, gateways: body.gateways ?? [] };
      } catch (err) {
        if (err instanceof Error && NO_CARD.some((p) => err.message.startsWith(p))) return null;
        throw err;
      }
    },
    enabled: Boolean(orgId && canRead),
    // Coming back from the gateway's tab is how the new balance shows up.
    refetchOnWindowFocus: true,
    // poll-budget: no interval; one read per mount/focus, staleTime-guarded, admins only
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
    invalidate: [aiCreditKeys.wallet(orgId ?? '_none')],
  });
}
