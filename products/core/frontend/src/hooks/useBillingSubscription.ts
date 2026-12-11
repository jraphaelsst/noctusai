/**
 * The org's managed subscriptions (`GET /api/billing/subscription`) and the customer's own
 * cancel (`POST /api/billing/cancel`), for both gateways (Stripe and Asaas).
 *
 * The cancel is "server decides": the answer is the updated subscription row, which the
 * mutation writes into the list the moment it lands (no refetch to see it). The list carries
 * NO `placeholderData` — it is org-scoped authorization data.
 */
import { useQuery } from '@tanstack/react-query';
import { listOps, useCacheWriteMutation } from '@noctusai/lib/cache-writes';

import { api } from '../lib/api';

export interface ManagedSubscription {
  id: string;
  status: string;
  plan_id: string;
  gateway: 'stripe' | 'asaas' | 'manual' | string;
  billing_cycle: string | null;
  currency: string | null;
  amount_cents: number | null;
  current_period_end: string | null;
  trial_ends_at: string | null;
  grace_ends_at: string | null;
  cancel_at_period_end: boolean;
  plans?: { id: string; nome: string } | null;
}

export interface BillingSubscriptionsData {
  subscriptions: ManagedSubscription[];
  payments: unknown[];
}

export const billingKeys = {
  subscriptions: ['core', 'billing', 'subscriptions'] as const,
};

/** Statuses in which a customer can still cancel (mirrors the server's `OPEN_STATUSES`). */
export const CANCELABLE_STATUSES = ['incomplete', 'trial', 'active', 'past_due', 'grace'];

export function useBillingSubscriptions() {
  return useQuery({
    queryKey: billingKeys.subscriptions,
    queryFn: async () =>
      (await api.get<{ data: BillingSubscriptionsData }>('/api/billing/subscription')).data,
  });
}

export interface CancelInput {
  subscriptionId: string;
  atPeriodEnd: boolean;
}

export function useCancelSubscription() {
  return useCacheWriteMutation<Partial<ManagedSubscription> & { id: string }, CancelInput>({
    mutationFn: async ({ subscriptionId, atPeriodEnd }) =>
      (
        await api.post<{ data: Partial<ManagedSubscription> & { id: string } }>('/api/billing/cancel', {
          subscription_id: subscriptionId,
          at_period_end: atPeriodEnd,
        })
      ).data,
    targets: [
      {
        queryKey: billingKeys.subscriptions,
        // The server decides the new state (canceled now, or scheduled): write its row over ours.
        commit: (old: BillingSubscriptionsData | undefined, saved) =>
          listOps.within(old, 'subscriptions', (rows) =>
            listOps.patch(rows, saved.id, {
              status: saved.status,
              cancel_at_period_end: saved.cancel_at_period_end,
              current_period_end: saved.current_period_end,
            } as Partial<ManagedSubscription>),
          ),
      },
    ],
  });
}
