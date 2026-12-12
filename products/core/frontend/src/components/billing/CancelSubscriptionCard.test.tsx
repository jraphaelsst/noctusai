/** Customer cancel card: both gateways, the server's answer lands without a refetch, a refusal is loud. */
import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const mockGet = vi.fn();
const mockPost = vi.fn();
vi.mock('../../lib/api', () => ({ api: { get: (...a: unknown[]) => mockGet(...a), post: (...a: unknown[]) => mockPost(...a) } }));

import { CancelSubscriptionCard } from './CancelSubscriptionCard';

const sub = (over: Record<string, unknown> = {}) => ({
  id: 's1', status: 'active', plan_id: 'p1', gateway: 'stripe', billing_cycle: 'monthly', currency: 'BRL',
  amount_cents: 9900, current_period_end: '2027-01-10T00:00:00+00:00', trial_ends_at: null, grace_ends_at: null,
  cancel_at_period_end: false, plans: { id: 'p1', nome: 'Corretor' }, ...over,
});

function setup(rows: unknown[]) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  mockGet.mockResolvedValue({ data: { subscriptions: rows, payments: [] } });
  render(
    <QueryClientProvider client={qc}>
      <CancelSubscriptionCard />
    </QueryClientProvider>,
  );
  return qc;
}

beforeEach(() => vi.resetAllMocks());

describe('CancelSubscriptionCard', () => {
  it.each(['stripe', 'asaas'])('offers cancel for a %s subscription and posts the choice', async (gateway) => {
    setup([sub({ gateway })]);
    fireEvent.click(await screen.findByRole('button', { name: 'Cancelar assinatura' }));
    expect(screen.getByText(gateway === 'asaas' ? /cobranças param agora/ : /não há nova cobrança/)).toBeTruthy();
    mockPost.mockResolvedValue({ data: sub({ gateway, cancel_at_period_end: true }) });
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar cancelamento' }));
    await waitFor(() => expect(mockPost).toHaveBeenCalledWith('/api/billing/cancel', { subscription_id: 's1', at_period_end: true }));
  });

  it('immediate cancel sends at_period_end=false and shows Cancelada from the answer, with no refetch', async () => {
    setup([sub()]);
    fireEvent.click(await screen.findByRole('button', { name: 'Cancelar assinatura' }));
    fireEvent.click(screen.getByLabelText(/Agora/));
    mockGet.mockReturnValue(new Promise(() => {})); // the settle refetch must not be what shows the result
    mockPost.mockResolvedValue({ data: sub({ status: 'canceled' }) });
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar cancelamento' }));
    await waitFor(() => expect(mockPost).toHaveBeenCalledWith('/api/billing/cancel', { subscription_id: 's1', at_period_end: false }));
    expect(await screen.findByText('Cancelada')).toBeTruthy();
  });

  it('shows the in-flight state while the request is pending', async () => {
    setup([sub()]);
    fireEvent.click(await screen.findByRole('button', { name: 'Cancelar assinatura' }));
    let release: (v: unknown) => void = () => {};
    mockPost.mockReturnValue(new Promise((r) => { release = r; }));
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar cancelamento' }));
    expect(await screen.findByRole('button', { name: 'Cancelando...' })).toBeTruthy();
    await act(async () => { release({ data: sub({ cancel_at_period_end: true }) }); });
  });

  it('a refusal is shown, never swallowed, and the subscription stays cancelable', async () => {
    setup([sub()]);
    fireEvent.click(await screen.findByRole('button', { name: 'Cancelar assinatura' }));
    mockPost.mockRejectedValue(new Error('Falha ao falar com um serviço externo'));
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar cancelamento' }));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Falha ao falar com um serviço externo');
    expect(screen.getByRole('button', { name: 'Confirmar cancelamento' })).toBeTruthy();
  });

  it('a scheduled cancel shows its date instead of a button', async () => {
    setup([sub({ cancel_at_period_end: true })]);
    expect(await screen.findByText(/Cancela em/)).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Cancelar assinatura' })).toBeNull();
  });

  it('a load failure is an alert with a retry, not an empty card', async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    mockGet.mockRejectedValue(new Error('offline'));
    render(<QueryClientProvider client={qc}><CancelSubscriptionCard /></QueryClientProvider>);
    expect((await screen.findByRole('alert')).textContent).toContain('offline');
    expect(screen.getByRole('button', { name: 'Tentar de novo' })).toBeTruthy();
  });
});
